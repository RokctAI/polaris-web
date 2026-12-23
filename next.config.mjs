/** @type {import('next').NextConfig} */
const nextConfig = {
  // Compose-time configuration for the SDKs this shell composes.
  //
  // `env` entries are inlined into the bundle at build time, which is what
  // makes this file the right place for a switch that is a PROPERTY OF THIS
  // SHELL rather than of a deployment: it is committed, it needs nothing set
  // in the Vercel project, and it cannot drift between environments.
  //
  // It is also the only durable place for one. An SDK-installed file is
  // rewritten by every compose - `scripts/compose.sh`
  // reconcile_tracked_host_files() spells out that even for a path this repo
  // tracks, "compose installs the SDK copy over it at build time" - and
  // composer.json is re-materialised from the registry template. next.config.mjs
  // is host-owned and installed by nobody, so it survives.
  env: {
    // This website serves one business, known from ROKCT_BASE_URL /
    // NEXT_PUBLIC_ROKCT_BASE_URL. "single-tenant" selects auth_sdk's
    // app/(auth)/tenant-link-single.ts, so logging in and signing up need no
    // local database. Unset would mean "database": every log-in then looks
    // the person up in Postgres first, and without POSTGRES_URL each right
    // password ends as if nothing happened.
    ROKCT_TENANT_LINK: "single-tenant",
  },
};

export default nextConfig;
