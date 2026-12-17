FROM node:18-alpine

WORKDIR /app

ENV NODE_ENV=production

COPY package*.json ./
RUN npm install --omit=dev && npm cache clean --force

COPY src ./src

ENV PORT=80 \
    PERSISTENCE=memory \
    CACHE_PROVIDER=memory \
    BROKER_PROVIDER=memory

EXPOSE 80

USER node

CMD ["node", "src/server.js"]
