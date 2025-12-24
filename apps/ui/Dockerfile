FROM node:18-alpine

WORKDIR /app

COPY apps/ui/package*.json ./apps/ui/
RUN cd apps/ui && npm install

COPY . .

WORKDIR /app/apps/ui

CMD ["npm", "run", "dev"]