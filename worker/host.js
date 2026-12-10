const DATA_KEY = "guide/schedule.json";
const MAX_BODY_BYTES = 8 * 1024 * 1024;
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const TIMEZONE = "Europe/Dublin";

function json(value, status = 200) {
  return new Response(JSON.stringify(value), {
    status,
    headers: {"content-type": "application/json; charset=utf-8", "cache-control": "no-store",
      "x-content-type-options": "nosniff"},
  });
}

function httpsUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === "https:" && !url.username && !url.password;
  } catch {
    return false;
  }
}

function validSnapshot(data) {
  return data?.schemaVersion === 1 && data.market === "IE" && data.timezone === TIMEZONE &&
    Number.isFinite(Date.parse(data.attemptedAt)) && Number.isFinite(Date.parse(data.lastSuccessful)) &&
    data.lastSuccessful <= data.attemptedAt && Array.isArray(data.range) && data.range.length === 2 &&
    data.range.every(day => DAY.test(day)) && Array.isArray(data.sources) && Array.isArray(data.listings) &&
    data.listings.length <= 18000 && data.listings.every(item =>
      typeof item.id === "string" && /^[0-9a-f]{20}$/.test(item.id) &&
      typeof item.title === "string" && item.title.length > 0 && httpsUrl(item.url) &&
      DAY.test(item.date) && item.date >= data.range[0] && item.date <= data.range[1] &&
      ["Sport", "Films", "Soaps", "News", "TV", "Streaming", "Radio"].includes(item.category) &&
      ["confirmed", "announced", "unverified", "rescheduled", "cancelled"].includes(item.status) &&
      (item.category === "Streaming" ? !item.start && !item.end && item.market === "IE" :
        item.start ? Number.isFinite(Date.parse(item.start)) : item.status !== "confirmed") &&
      (!item.end || Date.parse(item.end) > Date.parse(item.start))
    );
}

async function publish(request, bucket, requestUrl) {
  // Sites' dispatcher enforces the owner-private audience, including service requests.
  const origin = request.headers.get("origin");
  if (origin && origin !== requestUrl.origin) return json({error: "Cross-origin write rejected"}, 403);
  if (!request.headers.get("content-type")?.startsWith("application/json")) return json({error: "JSON required"}, 415);
  if (Number(request.headers.get("content-length")) > MAX_BODY_BYTES) return json({error: "Payload too large"}, 413);
  let payload;
  try {
    const stream = request.body.getReader();
    const chunks = [];
    let size = 0;
    for (;;) {
      const {done, value} = await stream.read();
      if (done) break;
      size += value.byteLength;
      if (size > MAX_BODY_BYTES) {
        await stream.cancel();
        return json({error: "Payload too large"}, 413);
      }
      chunks.push(value);
    }
    const bytes = new Uint8Array(size);
    let offset = 0;
    for (const chunk of chunks) {
      bytes.set(chunk, offset);
      offset += chunk.byteLength;
    }
    payload = JSON.parse(new TextDecoder().decode(bytes));
  } catch {
    return json({error: "Invalid JSON"}, 400);
  }
  const {schedule, units} = payload ?? {};
  if (!validSnapshot(schedule) || !units || Object.getPrototypeOf(units) !== Object.prototype ||
      Date.parse(schedule.attemptedAt) > Date.now() + 300000) {
    return json({error: "Snapshot validation failed"}, 422);
  }
  // Store the schedule and last-known-good unit state together to prevent a partial publish.
  const current = await bucket.head(DATA_KEY);
  if (current?.customMetadata.attemptedAt >= schedule.attemptedAt) {
    return json({error: "Snapshot is older than or equal to the current publication"}, 409);
  }
  const written = await bucket.put(DATA_KEY, JSON.stringify({schedule, units}), {
    customMetadata: {attemptedAt: schedule.attemptedAt},
    onlyIf: current ? {etagMatches: current.etag} : {etagDoesNotMatch: "*"},
  });
  if (!written) return json({error: "Another refresh completed first"}, 409);
  return json({lastSuccessful: schedule.lastSuccessful, attemptedAt: schedule.attemptedAt, count: schedule.listings.length});
}

export function createHost(assets) {
  async function stored(bucket) {
    const object = bucket && await bucket.get(DATA_KEY);
    return object ? object.json() : null;
  }

  return {
    async fetch(request, env) {
      const url = new URL(request.url);
      if (url.pathname === "/api/schedule" && request.method === "POST") {
        if (!env.BUCKET) return json({error: "Storage unavailable"}, 503);
        return publish(request, env.BUCKET, url);
      }
      if (!["GET", "HEAD"].includes(request.method)) return json({error: "Method not allowed"}, 405);
      if (url.pathname === "/api/cache") {
        const previous = await stored(env.BUCKET);
        return json(previous?.units ?? {});
      }
      if (url.pathname === "/api/health" || url.pathname === "/data/schedule.json") {
        const previous = await stored(env.BUCKET);
        const snapshot = previous?.schedule ?? JSON.parse(assets["/data/schedule.json"][1]);
        if (url.pathname === "/api/health") {
          return json({lastSuccessful: snapshot.lastSuccessful, attemptedAt: snapshot.attemptedAt, count: snapshot.listings.length, persisted: Boolean(previous)});
        }
        return json(snapshot);
      }
      const asset = assets[url.pathname === "/" ? "/index.html" : url.pathname];
      if (!asset) return new Response("Not found", {status: 404});
      const [type, contents, binary] = asset;
      const body = binary ? Uint8Array.from(atob(contents), digit => digit.charCodeAt(0)) : contents;
      return new Response(request.method === "HEAD" ? null : body, {
        headers: {"content-type": type, "cache-control": "private, no-cache", "x-content-type-options": "nosniff",
          "referrer-policy": "no-referrer"},
      });
    },
  };
}
