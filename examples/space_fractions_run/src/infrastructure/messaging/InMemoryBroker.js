'use strict';

const { Broker } = require('./broker.interface');

/** In-memory pub/sub broker; used by default for local runs and tests. */
class InMemoryBroker extends Broker {
  constructor() {
    super();
    this.subscriptions = new Map();
  }

  async publish(exchange, routingKey, message) {
    const key = `${exchange}:${routingKey}`;
    const handlers = this.subscriptions.get(key) || [];
    for (const handler of handlers) {
      await handler(message);
    }
  }

  async subscribe(queue, handler) {
    // Keep the interface queue-oriented; key by queue name for simplicity.
    if (!this.subscriptions.has(queue)) this.subscriptions.set(queue, []);
    this.subscriptions.get(queue).push(handler);
  }
}

module.exports = { InMemoryBroker };
