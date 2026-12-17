'use strict';

/** Message broker interface (RabbitMQ-compatible subset). */
class Broker {
  async publish(exchange, routingKey, message) { throw new Error('Not implemented'); }
  async subscribe(queue, handler) { throw new Error('Not implemented'); }
}

module.exports = { Broker };
