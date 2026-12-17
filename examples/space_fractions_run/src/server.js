'use strict';

const { buildApp } = require('./app');
const { config } = require('./config');
const logger = require('./infrastructure/logger');

const app = buildApp();

const server = app.listen(config.port, () => {
  logger.info('space_fractions_started', {
    port: config.port,
    persistence: config.persistence,
    cacheProvider: config.cacheProvider,
    brokerProvider: config.brokerProvider,
  });
});

function shutdown(signal) {
  logger.info('shutting_down', { signal });
  server.close(() => {
    process.exit(0);
  });
}

process.on('SIGTERM', () => shutdown('SIGTERM'));
process.on('SIGINT', () => shutdown('SIGINT'));

module.exports = { server };
