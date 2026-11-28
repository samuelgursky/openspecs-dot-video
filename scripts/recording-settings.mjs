// Expand the reviewed public mode fields while preserving their published relationships.
const numberKey = (fps) => fps === 23.98 ? 23.976 : fps;
const rateList = /^((?:\d+(?:\.\d+)?i?)(?:\/\d+(?:\.\d+)?i?)*)$/;
const rateValues = (value) => Array.isArray(value) ? value : [value];
export function bitrateBounds(m) {
    if (!m.mbps)
        return null;
    const [lo, hi] = m.mbps;
    if (lo == null)
        return hi == null ? null : `Up to ${hi}`;
    if (hi == null)
        return `From ${lo}`;
    return lo === hi ? String(lo) : `${lo}–${hi}`;
}
/**
 * Expand explicit frame-rate and bitrate settings. Independently listed project rates,
 * capture speeds, media limits and quality options do not establish pairings.
 */
export function recordingSettings(m) {
    const rows = [];
    const projects = new Set((m.rates ?? []).map(numberKey));
    const captures = new Set((m.captureRates ?? []).map(numberKey));
    const reported = new Set();
    const offSpeed = !!(m.slowQuick || m.offSpeed);
    const playbackOnly = offSpeed || /are playback rates\b/i.test(m.captureCondition ?? '');
    const scopeAt = (n) => captures.has(n) ? 'Capture' : projects.has(n) && !playbackOnly ? 'Project' : 'Published rate';
    function add(frame, scope, bitrate, extra = {}) {
        const fps = frame == null ? null : numberKey(Number(frame.replace(/i$/, '')));
        const hasRate = fps !== null && Number.isFinite(fps);
        const row = { frame, scope, fps: hasRate ? fps : null, bitrate, ...extra };
        if (hasRate && fps !== null) {
            reported.add(fps);
            // An off-speed playback timebase alone doesn't identify the sensor's capture settings.
            if (scope !== 'Playback') {
                const depth = Object.entries(m.bitDepthByFps ?? {}).find(([k]) => numberKey(Number(k)) === fps);
                if (depth)
                    row.depth = depth[1];
                const profiles = Object.entries(m.codecProfilesByFps ?? {}).filter(([, rates]) => rates.some(r => numberKey(r) === fps));
                // If profiles share a timebase, their bitrate pairings are unspecified.
                if (profiles.length && !row.codec)
                    row.codec = profiles.map(([profile]) => profile).join(' / ');
            }
        }
        rows.push(row);
    }
    for (const [key, value] of Object.entries(m.mbpsByFps ?? {})) {
        const qualified = /^(4:\d:\d) (\S+)$/.exec(key);
        const rates = rateList.exec(qualified?.[2] ?? key);
        if (rates) {
            for (const token of rates[1].split('/')) {
                const n = numberKey(parseFloat(token));
                for (const bitrate of rateValues(value)) {
                    const medium = m.mediaByFpsMbps?.[String(n)]?.[String(bitrate)];
                    add(token, token.endsWith('i') ? 'Interlaced' : scopeAt(n), bitrate, {
                        ...(qualified ? { chroma: qualified[1] } : {}),
                        ...(medium ? { qualifier: `${medium} required` } : {}),
                    });
                }
            }
            continue;
        }
        if (key === 'all_published_progressive_rates' && projects.size > 0 && !playbackOnly) {
            for (const n of projects)
                for (const bitrate of rateValues(value))
                    add(String(n), 'Progressive', bitrate);
            continue;
        }
        const interval = /^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?) slow_fast$/.exec(key);
        if (interval) {
            for (const bitrate of rateValues(value))
                add(null, 'Slow / fast rate group', bitrate, { frameGroup: `${interval[1]}–${interval[2]} fps` });
            continue;
        }
        // Retain manufacturer conditions without inventing a timebase.
        const chroma = key.match(/4:\d:\d/)?.[0] ?? key.match(/YCC(4)(\d)(\d)/)?.slice(1).join(':');
        const depth = key.match(/(\d+)[ -]bit/i)?.[1];
        for (const bitrate of rateValues(value))
            add(null, 'Published condition', bitrate, {
                qualifier: key.replace(/_/g, ' '), chroma, depth: depth ? Number(depth) : undefined,
            });
    }
    for (const item of m.bitrateConditions ?? []) {
        const frame = item.frameRate == null ? null : String(item.frameRate);
        const scope = item.frameRole === 'playback' ? 'Playback' : item.frameRole === 'reference' ? 'Reference rate' : item.frameRate != null ? scopeAt(numberKey(item.frameRate))
            : item.frameGroup ? 'Frame-rate band' : 'Published condition';
        add(frame, scope, item.mbps, { qualifier: item.condition, codec: item.codec, frameGroup: item.frameGroup });
    }
    const basis = m.mbpsBasisFps;
    const bounds = bitrateBounds(m);
    if (basis != null && bounds && !reported.has(numberKey(basis))) {
        const single = m.mbps?.[0] != null && m.mbps[0] === m.mbps[1] ? m.mbps[0] : null;
        add(String(basis), 'Reference rate', single, single == null ? { rateLabel: bounds } : {});
    }
    for (const n of captures)
        if (!reported.has(n))
            add(String(n), 'Capture', null);
    // Separate playback timebases from capture on off-speed modes, even where numbers coincide.
    for (const n of projects)
        if (!reported.has(n) || playbackOnly && captures.has(n)) {
            add(String(n), playbackOnly || captures.size ? 'Playback' : 'Project', null);
        }
    for (const rates of Object.values(m.codecProfilesByFps ?? {})) {
        for (const n of rates)
            if (!reported.has(numberKey(n)))
                add(String(n), 'Published rate', null);
    }
    for (const token of Object.keys(m.bitDepthByFps ?? {})) {
        if (!reported.has(numberKey(Number(token))))
            add(token, 'Published rate', null);
    }
    for (const bitrate of m.bitrateSettingsMbps ?? [])
        add(null, 'Bitrate setting', bitrate);
    if (!rows.length)
        add(null, 'Mode', null);
    return rows;
}
/** Scope and completeness of the exact values rendered in each table row. */
export function recordingCells(m, setting) {
    const mediaLimits = m.fpsByMedia?.map(item => item.max) ?? [];
    const modeLimit = mediaLimits.length ? Math.max(...mediaLimits) : m.maxFps;
    const overdriveLimits = m.overdriveFpsByMedia?.map(item => item.max) ?? [];
    const ceiling = modeLimit ?? m.sqMaxFps ?? (overdriveLimits.length ? Math.max(...overdriveLimits) : null);
    const hasLimitOnly = setting.scope === 'Mode' && ceiling != null;
    const depth = setting.depth ?? (m.bitDepthByFps ? null : m.bitDepth);
    const chroma = setting.chroma ?? m.chroma;
    const codec = setting.codec ?? m.codec;
    const genericRate = setting.scope === 'Mode' || !m.mbpsByFps && m.mbpsBasisFps == null && !m.bitrateSettingsMbps?.length && !m.bitrateConditions?.length;
    const rate = setting.bitrate != null ? String(setting.bitrate) : setting.rateLabel ?? (genericRate ? bitrateBounds(m) : null);
    const modeWide = rate != null && setting.bitrate == null && setting.rateLabel == null;
    const missing = [];
    if (!m.recordingLabel && !m.mode)
        missing.push('name');
    if (!m.width || !m.height)
        missing.push('resolution');
    if (!codec)
        missing.push('codec');
    if (depth == null)
        missing.push('bitDepth');
    if (!chroma)
        missing.push('chroma');
    if (setting.frame == null && !setting.frameGroup && !hasLimitOnly)
        missing.push('frameRate');
    if (rate == null)
        missing.push('dataRate');
    else if (modeWide && setting.frame != null)
        missing.push('dataRateAtFrameRate');
    return {
        ceiling, hasLimitOnly, depth, chroma, codec, rate, modeWide, missing,
        limitScope: modeLimit != null ? 'Capture limit' : m.sqMaxFps != null ? 'Slow & Quick limit' : 'Sensor Overdrive limit',
        rateNum: setting.bitrate ?? (setting.rateLabel || genericRate && setting.frame == null ? m.mbps?.[1] ?? m.mbps?.[0] ?? null : null),
    };
}
