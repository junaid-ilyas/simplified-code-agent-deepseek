'use strict';

const express = require('express');
const { metrics } = require('./metrics');

/**
 * Shared Express app factory. Keeps server startup and tests on the same app.
 */
function createApp() {
  const app = express();
  app.use(express.json());

  // Lightweight request latency histogram + request log.
  app.use((req, res, next) => {
    const start = process.hrtime.bigint();
    res.on('finish', () => {
      const secs = Number(process.hrtime.bigint() - start) / 1e9;
      metrics.observe('request_duration_seconds', secs, { route: req.path });
    });
    next();
  });

  return app;
}

function json(res, status, payload) {
  res.status(status).json(payload);
}

module.exports = { createApp, json };
