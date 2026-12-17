// No caption cues in this reel: the 1-9 checklist rows appear exactly as each point is spoken and act as the
// subtitles (his spoken counts between points are not listed).
const WCUES = [];
WCUES.forEach(([s, e, ws]) => CUES.push([T(s), T(e), ws.map(([t, x]) => [T(t), x])]));
