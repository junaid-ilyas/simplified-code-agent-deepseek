'use strict';

/** Cache interface (Redis-compatible subset). */
class Cache {
  async get(key) { throw new Error('Not implemented'); }
  async set(key, value, ttlSeconds = 300) { throw new Error('Not implemented'); }
  async del(key) { throw new Error('Not implemented'); }
}

module.exports = { Cache };
