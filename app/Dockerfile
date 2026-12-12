FROM node:22-alpine3.25 AS dependencies
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --ignore-scripts --no-audit --no-fund

FROM alpine:3.25
RUN apk add --no-cache libstdc++ ca-certificates \
    && addgroup -S node && adduser -S -G node node
COPY --from=dependencies /usr/local/bin/node /usr/local/bin/node
WORKDIR /app
ENV NODE_ENV=production HOST=0.0.0.0 PORT=3000
COPY --from=dependencies /app/node_modules ./node_modules
COPY package.json ./
COPY src/ ./src/
USER node
EXPOSE 3000
HEALTHCHECK --interval=3s --timeout=3s --retries=8 CMD node -e "fetch('http://127.0.0.1:'+process.env.PORT+'/health').then(r=>r.json()).then(d=>process.exit(d.status==='ok'?0:1)).catch(()=>process.exit(1))"
CMD ["node", "src/server.js"]
