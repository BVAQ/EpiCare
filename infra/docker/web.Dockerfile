# syntax=docker/dockerfile:1.7
# Build context: repository root. Dev image: runs the Vite dev server with HMR.
# (A production image would `pnpm build` and serve dist/ from nginx instead.)
FROM node:20-alpine

ENV PNPM_HOME=/pnpm \
    PATH=/pnpm:$PATH \
    COREPACK_ENABLE_DOWNLOAD_PROMPT=0
RUN corepack enable

# Same relative layout as the repo so ../../packages/api-types resolves.
WORKDIR /app/apps/web

COPY apps/web/package.json apps/web/pnpm-lock.yaml apps/web/.npmrc ./
RUN --mount=type=cache,id=pnpm,target=/pnpm/store \
    corepack install && pnpm install --frozen-lockfile

COPY packages/api-types /app/packages/api-types
COPY apps/web ./

# node:20-alpine ships an unprivileged `node` user.
RUN chown -R node:node /app
USER node

EXPOSE 5173
CMD ["pnpm", "exec", "vite", "--host", "0.0.0.0", "--port", "5173", "--strictPort"]
