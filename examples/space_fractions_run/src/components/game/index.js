'use strict';

const { GameService } = require('./game.service');
const { createGameRoutes, HELP_TEXT } = require('./game.routes');

module.exports = { GameService, createGameRoutes, HELP_TEXT };
