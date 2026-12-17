'use strict';

const { UserService } = require('./user.service');
const { createUserRoutes, createAdminRoutes } = require('./user.routes');
const { requireAuth, requireRole } = require('./auth.middleware');

module.exports = {
  UserService,
  createUserRoutes,
  createAdminRoutes,
  requireAuth,
  requireRole,
};
