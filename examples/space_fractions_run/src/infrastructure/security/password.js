'use strict';

const crypto = require('crypto');
const { config } = require('../../config');

/**
 * Zero-dependency password hashing (PBKDF2-SHA256) for secure password storage.
 * Format: pbkdf2$<iterations>$<saltB64>$<hashB64>
 */
function hashPassword(password, salt = crypto.randomBytes(16)) {
  const iterations = 100000;
  const hash = crypto.pbkdf2Sync(password, salt, iterations, 32, 'sha256');
  return `pbkdf2$${iterations}$${salt.toString('base64')}$${hash.toString('base64')}`;
}

function verifyPassword(password, stored) {
  const parts = String(stored).split('$');
  if (parts.length !== 4 || parts[0] !== 'pbkdf2') return false;
  const iterations = parseInt(parts[1], 10);
  const salt = Buffer.from(parts[2], 'base64');
  const expected = Buffer.from(parts[3], 'base64');
  const actual = crypto.pbkdf2Sync(password, salt, iterations, 32, 'sha256');
  return crypto.timingSafeEqual(actual, expected);
}

module.exports = { hashPassword, verifyPassword };
