const configuredOrigin = process.env.AXIOM_BACKEND_ORIGIN
if (!configuredOrigin) {
  throw new Error('Set AXIOM_BACKEND_ORIGIN to the HTTPS origin of the deployed FastAPI service.')
}

const backend = new URL(configuredOrigin)
if (backend.protocol !== 'https:' || backend.pathname !== '/' || backend.search || backend.hash ||
    backend.username || backend.password) {
  throw new Error('AXIOM_BACKEND_ORIGIN must be an HTTPS origin without a path, credentials, query, or fragment.')
}

// Keep API cookies on the frontend origin through an external rewrite.
const workspaceRoutes = [
  'dashboard', 'overview', 'funds', 'discovery', 'investors', 'ranking', 'rankings', 'outreach',
  'approvals', 'voice', 'relationships', 'team', 'analytics', 'reports', 'research', 'assistant',
  'evaluation', 'audit', 'settings',
]

export const config = {
  framework: 'vite',
  outputDirectory: 'dist',
  rewrites: [
    { source: '/api/:path*', destination: `${backend.origin}/api/:path*` },
    { source: '/health', destination: `${backend.origin}/health` },
    ...workspaceRoutes.map(path => ({ source: '/' + path, destination: '/index.html' })),
  ],
}
