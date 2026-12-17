'use strict';

const DEFAULTS = {
  PORT: 3000,
  NODE_ENV: 'development',
  LOG_LEVEL: 'info',
  PERSISTENCE: 'memory',
  DATABASE_URL: 'postgresql://spacefractions:spacefractions@localhost:5432/spacefractions',
  CACHE_PROVIDER: 'memory',
  REDIS_URL: 'redis://localhost:6379',
  BROKER_PROVIDER: 'memory',
  RABBITMQ_URL: 'amqp://localhost',
  AUTH_SECRET: 'dev-secret-change-me',
  TOKEN_TTL_SECONDS: 3600,
};

const env = process.env;

const config = {
  port: parseInt(env.PORT || String(DEFAULTS.PORT), 10),
  nodeEnv: env.NODE_ENV || DEFAULTS.NODE_ENV,
  logLevel: env.LOG_LEVEL || DEFAULTS.LOG_LEVEL,
  persistence: env.PERSISTENCE || DEFAULTS.PERSISTENCE,
  databaseUrl: env.DATABASE_URL || DEFAULTS.DATABASE_URL,
  cacheProvider: env.CACHE_PROVIDER || DEFAULTS.CACHE_PROVIDER,
  redisUrl: env.REDIS_URL || DEFAULTS.REDIS_URL,
  brokerProvider: env.BROKER_PROVIDER || DEFAULTS.BROKER_PROVIDER,
  rabbitmqUrl: env.RABBITMQ_URL || DEFAULTS.RABBITMQ_URL,
  authSecret: env.AUTH_SECRET || DEFAULTS.AUTH_SECRET,
  tokenTtlSeconds: parseInt(env.TOKEN_TTL_SECONDS || String(DEFAULTS.TOKEN_TTL_SECONDS), 10),
};

module.exports = { config, DEFAULTS };
