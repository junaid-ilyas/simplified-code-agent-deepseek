'use strict';

const { Broker } = require('./broker.interface');

/**
 * RabbitMQ-backed broker (recommended default stack: RabbitMQ 3). Uses amqplib,
 * which is added as an optional dependency and only required when
 * BROKER_PROVIDER=rabbitmq.
 */
class RabbitMqBroker extends Broker {
  constructor(channel) {
    super();
    this.channel = channel;
  }

  async publish(exchange, routingKey, message) {
    await this.channel.assertExchange(exchange, 'topic', { durable: true });
    this.channel.publish(exchange, routingKey, Buffer.from(JSON.stringify(message)));
  }

  async subscribe(queue, handler) {
    await this.channel.assertQueue(queue, { durable: true });
    await this.channel.consume(queue, async (msg) => {
      if (!msg) return;
      await handler(JSON.parse(msg.content.toString()));
      this.channel.ack(msg);
    });
  }
}

async function createRabbitMqBroker() {
  const { config } = require('../../config');
  const amqp = require('amqplib');
  const connection = await amqp.connect(config.rabbitmqUrl);
  const channel = await connection.createChannel();
  return new RabbitMqBroker(channel);
}

module.exports = { RabbitMqBroker, createRabbitMqBroker };
