'use strict';

const { config } = require('../../config');
const { InMemoryCache } = require('./InMemoryCache');

let cacheInstance = null;

async function getCache() {
  if (cacheInstance) return cacheInstance;
  if (config.cacheProvider === 'redis') {
    const { createRedisCache } = require('./RedisCache');
    cacheInstance = await createRedisCache();
  } else {
    cacheInstance = new InMemoryCache();
  }
  return cacheInstance;
}

module.exports = { getCache, InMemoryCache };
