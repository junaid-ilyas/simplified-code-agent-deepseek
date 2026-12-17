'use strict';

const { AuthenticationError } = require('../../errors');

/**
 * OAuth2-style bearer authentication middleware. Verifies HMAC-signed tokens
 * issued by UserComponent and attaches the resolved User to req.user.
 */
function requireAuth(userService) {
  return async (req, res, next) => {
    try {
      const header = req.headers.authorization || '';
      const [scheme, token] = header.split(' ');
      if (scheme !== 'Bearer' || !token) throw new AuthenticationError('Bearer token required');
      req.user = await userService.authenticate(token);
      next();
    } catch (err) {
      next(err);
    }
  };
}

function requireRole(role) {
  return (req, res, next) => {
    if (!req.user) return next(new AuthenticationError('Authentication required'));
    if (req.user.role !== role) {
      const { AuthorizationError } = require('../../errors');
      return next(new AuthorizationError(`Role ${role} required`));
    }
    next();
  };
}

module.exports = { requireAuth, requireRole };
