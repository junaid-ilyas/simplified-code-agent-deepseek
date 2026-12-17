'use strict';

// Lazy postgres pool. The pool is only created when a postgres repository is
// requested (avoids hard failure for memory-mode tests/local runs).

let pool = null;

function getPool() {
  if (!pool) {
    const { Pool } = require('pg');
    const { config } = require('../config');
    pool = new Pool({ connectionString: config.databaseUrl, max: 10 });
  }
  return pool;
}

async function closePool() {
  if (pool) {
    await pool.end();
    pool = null;
  }
}

module.exports = { getPool, closePool };
