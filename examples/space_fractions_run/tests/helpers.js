'use strict';

const { buildApp } = require('../src/app');

/**
 * Start the app on an ephemeral port and return a small test context.
 */
async function createTestContext() {
  const app = buildApp();
  const server = app.listen(0);
  await new Promise((resolve) => server.once('listening', resolve));
  const { port } = server.address();
  const baseUrl = `http://127.0.0.1:${port}`;

  async function request(method, path, { token, body } = {}) {
    const headers = {};
    if (token) headers.Authorization = `Bearer ${token}`;
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    const res = await fetch(`${baseUrl}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const text = await res.text();
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
    return { status: res.status, data };
  }

  async function register(username, password = 'secret123') {
    const res = await request('POST', '/auth/register', { body: { username, password } });
    if (res.status !== 201) throw new Error(`register failed: ${JSON.stringify(res.data)}`);
    return res.data.token;
  }

  async function registerAdmin(username = 'root-admin') {
    const token = await register(username);
    const services = app.locals.services;
    const record = await services.userService.userRepository.findByUsername(username);
    record.role = 'admin';
    // Re-issue a token with the admin role directly.
    const { signToken } = require('../src/infrastructure/security');
    return { token: signToken({ sub: record.id, username: record.username, role: 'admin' }), userId: record.id };
  }

  return {
    app,
    server,
    baseUrl,
    request,
    register,
    registerAdmin,
    close: () => new Promise((resolve) => server.close(resolve)),
  };
}

module.exports = { createTestContext };
