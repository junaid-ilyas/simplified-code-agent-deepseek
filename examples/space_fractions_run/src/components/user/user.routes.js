'use strict';

const express = require('express');
const { json } = require('../../infrastructure/http');
const { ValidationError } = require('../../errors');
const { requireAuth, requireRole } = require('./auth.middleware');

/**
 * UserComponent REST routes: /auth/* and /admin/users.
 */
function createUserRoutes(userService) {
  const router = express.Router();

  router.post('/register', async (req, res, next) => {
    try {
      const { username, password } = req.body || {};
      if (!username || !password) throw new ValidationError('username and password are required');
      if (String(password).length < 6) throw new ValidationError('password must be at least 6 characters');
      const result = await userService.register({ username, password });
      json(res, 201, result);
    } catch (err) {
      next(err);
    }
  });

  router.post('/login', async (req, res, next) => {
    try {
      const { username, password } = req.body || {};
      if (!username || !password) throw new ValidationError('username and password are required');
      json(res, 200, await userService.login({ username, password }));
    } catch (err) {
      next(err);
    }
  });

  router.get('/me', requireAuth(userService), async (req, res, next) => {
    try {
      json(res, 200, { user: req.user.toJSON() });
    } catch (err) {
      next(err);
    }
  });

  return router;
}

function createAdminRoutes(userService) {
  const router = express.Router();
  router.get('/users', requireAuth(userService), requireRole('admin'), async (req, res, next) => {
    try {
      json(res, 200, (await userService.listAll()).map((u) => u.toJSON()));
    } catch (err) {
      next(err);
    }
  });
  return router;
}

module.exports = { createUserRoutes, createAdminRoutes };
