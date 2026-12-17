'use strict';

const { Admin } = require('../../domain/Admin');
const { createAdminRouter } = require('./admin.routes');

module.exports = { Admin, createAdminRouter };
