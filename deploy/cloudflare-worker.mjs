// Stable dashboard/API origin; the Python backend and WebRTC media remain separate.
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith('/api/')) return env.ASSETS.fetch(request);
    let origin;
    try {
      origin = new URL(env.BACKEND_ORIGIN);
      if (origin.protocol !== 'https:' || origin.username || origin.password || origin.pathname !== '/' || origin.search || origin.hash)
        throw new Error('Invalid backend origin');
    } catch {
      return Response.json({detail:'BACKEND_NOT_CONFIGURED'},{status:503,headers:{'Cache-Control':'no-store'}});
    }
    const upstream = new URL(url.pathname + url.search, origin);
    try {
      return await fetch(new Request(upstream, request), {redirect:'manual'});
    } catch {
      return Response.json({detail:'BACKEND_UNAVAILABLE'},{status:503,headers:{'Cache-Control':'no-store'}});
    }
  }
};
