# ================================
# Build Stage
# ================================
FROM node:22-alpine AS builder

WORKDIR /app

# Install Dependencies
COPY package.json package-lock.json ./
RUN npm ci

# Copy source
COPY . .

# Build the SvelteKit app
RUN npm run build

# Drop devDependencies in place, so no second install is needed
RUN npm prune --omit=dev

# ================================
# Runtime Stage
# ================================
FROM node:22-alpine AS runtime

WORKDIR /app

ENV NODE_ENV=production \
    HOST=0.0.0.0 \
    PORT=5173

# Optional: upgrade Alpine packages
# RUN apk upgrade --no-cache

# Copy only production dependencies
# COPY package.json package-lock.json ./
# RUN npm ci --omit=dev

# Copy built output from builder
# COPY --from=builder /app/build ./build

# Optional: Copy static assets if needed
# COPY --from=builder /app/package.json ./

# with adapter-node, Vite usually bundles your dependencies into build/ already,
# so the runtime may need no node_modules at all.
# Try dropping the node_modules and package.json COPY lines and see if node build starts.
# If it runs, you get a much smaller image. If it complains about a missing module, 
# move that package from devDependencies to dependencies.

# COPY --from=builder --chown=node:node /app/package.json ./package.json
# COPY --from=builder --chown=node:node /app/node_modules ./node_modules
COPY --from=builder --chown=node:node /app/build ./build

USER node

EXPOSE 5173

CMD ["node", "build"]
