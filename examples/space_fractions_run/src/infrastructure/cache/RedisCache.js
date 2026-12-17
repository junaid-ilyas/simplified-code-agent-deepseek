'use strict';

const { Cache } = require('./cache.interface');

/**
 * Redis-backed cache (recommended default stack: Redis 6). Uses the redis
 * package, which is added as an optional dependency and only required when
 * CACHE_PROVIDER=redis.
 */
class RedisCache extends Cache {
  constructor(redisClient) {
    super();
    this.client = redisClient;
  }

  async get(key) {
    const value = await this.client.get(key);
    return value === null ? null : JSON.parse(value);
  }

  async set(key, value, ttlSeconds = 300) {
    await this.client.set(key, JSON.stringify(value), 'EX', ttlSeconds);
  }

  async del(key) {
    await this.client.del(key);
  }
}

function createRedisCache() {
  const { config } = require('../../config');
  const { createClient } = require('redis');
  const client = createClient({ url: config.redisUrl });
  client.on('error', (err) => {
    const { error } = require('../logger');
    error('redis_client_error', { err: err.message });
  });
  return client.connect().then(() => new RedisCache(client));
}

module.exports = { RedisCache, createRedisCache };
