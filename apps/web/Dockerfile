FROM node:20-alpine

ENV NEXT_TELEMETRY_DISABLED=1
RUN apk add --no-cache openssl && corepack enable && corepack prepare pnpm@9.15.9 --activate

WORKDIR /app
COPY package.json ./
RUN pnpm install
COPY . .
RUN pnpm prisma generate && pnpm build && pnpm test && pnpm typecheck

EXPOSE 3000
CMD ["pnpm", "start"]
