// Connection state alone does not establish that media is arriving or playing.
export function cameraPhase(status) {
  if (!status) return 'unknown';
  if (status.stream === true) return 'live';
  if (['new', 'connecting'].includes(status.publisher_state)) return 'connecting';
  return status.publisher_state === 'connected' ? 'stale' : 'idle';
}
export function viewerPhase(connection, stats) {
  if (typeof stats?.decoded === 'number' && stats.decoded > 0 && typeof stats.age_ms === 'number')
    return stats.age_ms < 5000 ? 'live' : 'stale';
  return connection === 'connected' ? 'waiting_frames' : connection === 'connecting' ? 'connecting' : 'idle';
}
export function savedCount(status) {
  const value = status?.pipeline?.storage?.total_ready;
  return Number.isInteger(value) && value >= 0 ? value : null;
}
