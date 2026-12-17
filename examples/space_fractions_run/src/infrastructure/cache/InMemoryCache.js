'use strict';

const { Cache } = require('./cache.interface');

/** In-memory cache with TTL support; used by default for local runs and tests. */
class InMemoryCache extends Cache {
  constructor() {
    super();
    this.store = new Map();
  }

  async get(key) {
    const entry = this.store.get(key);
    if (!entry) return null;
    if (entry.expiresAt <= Date.now()) {
      this.store.delete(key);
      return null;
    }
    return entry.value;
  }

  async set(key, value, ttlSeconds = 300) {
    this.store.set(key, { value, expiresAt: Date.now() + ttlSeconds * 1000 });
  }

  async del(key) {
    this.store.delete(key);
  }
}

module.exports = { InMemoryCache };
