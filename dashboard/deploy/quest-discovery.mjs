// Published through authenticated Cloudflare deployment, never a public write API.
export const productionProject = 'ggwckgaqubsxaztmgian';
export function questEndpoint(env, now = Date.now()) {
  try {
    const data = JSON.parse(env.QUEST_PRODUCTION_ENDPOINT || 'null');
    const url = new URL(data.backend_url);
    const expiry = Date.parse(data.expires_at);
    if (data.environment !== 'production' || data.project_ref !== productionProject ||
        env.PRODUCTION_SUPABASE_URL !== `https://${productionProject}.supabase.co` ||
        !/^[a-f0-9]{24}$/.test(data.backend_instance) || !Number.isFinite(expiry) || expiry <= now || expiry > now + 86400000 ||
        url.protocol !== 'https:' || !/^[a-z0-9-]+\.trycloudflare\.com$/.test(url.hostname) ||
        url.username || url.password || url.pathname !== '/' || url.search || url.hash || url.port) return null;
    return {backend_url:url.origin, backend_instance:data.backend_instance, environment:'production', project_ref:productionProject, expires_at:data.expires_at};
  } catch { return null; }
}
