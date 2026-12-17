'use strict';

const { config } = require('../../config');
const { InMemoryBroker } = require('./InMemoryBroker');

let brokerInstance = null;

async function getBroker() {
  if (brokerInstance) return brokerInstance;
  if (config.brokerProvider === 'rabbitmq') {
    const { createRabbitMqBroker } = require('./RabbitMqBroker');
    brokerInstance = await createRabbitMqBroker();
  } else {
    brokerInstance = new InMemoryBroker();
  }
  return brokerInstance;
}

module.exports = { getBroker, InMemoryBroker };
