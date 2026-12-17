'use strict';

const crypto = require('crypto');
const { config } = require('../../config');

/**
 * Zero-dependency HMAC-SHA256 JWT-style bearer token. OAuth2-compatible bearer
 * transport is implemented in the auth middleware; the token format is kept
 * dependency-free so the default stack runs without external services.
 */
function base64UrlEncode(value) {
  return Buffer.from(value).toString('base64url');
}

function base64UrlDecode(value) {
  return Buffer.from(value, 'base64url').toString('utf8');
}

function signToken(payload, ttlSeconds = config.tokenTtlSeconds) {
  const header = { alg: 'HS256', typ: 'JWT' };
  const now = Math.floor(Date.now() / 1000);
  const body = { ...payload, iat: now, exp: now + ttlSeconds };
  const headerPart = base64UrlEncode(JSON.stringify(header));
  const bodyPart = base64UrlEncode(JSON.stringify(body));
  const signature = crypto
    .createHmac('sha256', config.authSecret)
    .update(`${headerPart}.${bodyPart}`)
    .digest('base64url');
  return `${headerPart}.${bodyPart}.${signature}`;
}

function verifyToken(token) {
  const parts = String(token).split('.');
  if (parts.length !== 3) return null;
  const [headerPart, bodyPart, signature] = parts;
  const expected = crypto
    .createHmac('sha256', config.authSecret)
    .update(`${headerPart}.${bodyPart}`)
    .digest('base64url');
  const actual = Buffer.from(signature);
  const expectedBuf = Buffer.from(expected);
  if (actual.length !== expectedBuf.length || !crypto.timingSafeEqual(actual, expectedBuf)) {
    return null;
  }
  const payload = JSON.parse(base64UrlDecode(bodyPart));
  if (payload.exp && payload.exp < Math.floor(Date.now() / 1000)) return null;
  return payload;
}

module.exports = { signToken, verifyToken };
