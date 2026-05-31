import { AlertTriangle, CheckCircle2, Images, Loader2, Plus, RefreshCcw, Search, Sparkles, X } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';

const CATEGORIES = ['positive', 'negative', 'hard_negative'];

function linesToQueries(value) {
  return value.split('\n').map((line) => line.trim()).filter(Boolean);
}

function SummaryMetric({ label, value }) {
  return (
    <div>
      <span>{label}</span>
      <strong>{value ?? 0}</strong>
    </div>
  );
}

function RangeControl({ label, value, min, max, step = 1, suffix = '', onChange, disabled = false }) {
  return (
    <label className="range-control">
      <span>
        <strong>{label}</strong>
        <em>{value}{suffix}</em>
      </span>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

function CutoutBoxPreview({ title, src, width, height, bbox, emptyText }) {
  const viewWidth = Math.max(1, Number(width) || 1);
  const viewHeight = Math.max(1, Number(height) || 1);
  const aspect = viewWidth / viewHeight;
  const stageStyle = aspect >= 1
    ? { width: 'calc(100% - 16px)', height: `${100 / aspect}%` }
    : { width: `${100 * aspect}%`, height: 'calc(100% - 16px)' };
  return (
    <div className="cutout-box-preview">
      <div className="cutout-box-frame">
        {src ? (
          <div className="cutout-image-stage" style={stageStyle}>
            <img src={src} alt="" loading="lazy" />
            {bbox ? (
              <svg viewBox={`0 0 ${viewWidth} ${viewHeight}`} preserveAspectRatio="none" aria-hidden="true">
                <rect
                  x={bbox[0]}
                  y={bbox[1]}
                  width={Math.max(1, bbox[2] - bbox[0])}
                  height={Math.max(1, bbox[3] - bbox[1])}
                />
              </svg>
            ) : null}
          </div>
        ) : (
          <div className="missing-preview">{emptyText || 'No preview'}</div>
        )}
      </div>
      <span>{title}</span>
    </div>
  );
}

function SyntheticObjectZoom({ item }) {
  const object = item?.objects?.[0];
  const bbox = object?.bbox_xyxy || item?.bbox_xyxy;
  const imageWidth = Number(item?.width) || 1;
  const imageHeight = Number(item?.height) || 1;
  if (!bbox || bbox.length < 4 || !item?.file_url) {
    return <div className="synthetic-zoom-empty">No bbox metadata for zoom crop.</div>;
  }
  const bboxWidth = Math.max(1, bbox[2] - bbox[0]);
  const bboxHeight = Math.max(1, bbox[3] - bbox[1]);
  const cropWidth = 360;
  const cropHeight = 260;
  const scale = Math.min(10, Math.max(2, Math.min(cropWidth / bboxWidth, cropHeight / bboxHeight) * 0.72));
  const centerX = (bbox[0] + bbox[2]) / 2;
  const centerY = (bbox[1] + bbox[3]) / 2;
  const translateX = cropWidth / 2 - centerX * scale;
  const translateY = cropHeight / 2 - centerY * scale;
  const boxStyle = {
    left: bbox[0] * scale + translateX,
    top: bbox[1] * scale + translateY,
    width: bboxWidth * scale,
    height: bboxHeight * scale,
  };
  return (
    <div className="synthetic-zoom-panel">
      <div className="synthetic-zoom-stage" style={{ width: cropWidth, height: cropHeight }}>
        <img
          src={item.file_url}
          alt=""
          style={{
            width: imageWidth * scale,
            height: imageHeight * scale,
            transform: `translate(${translateX}px, ${translateY}px)`,
          }}
        />
        <span className="synthetic-zoom-box" style={boxStyle} />
      </div>
      <div className="synthetic-zoom-meta">
        <span>{Math.round(bboxWidth)} x {Math.round(bboxHeight)} px bbox</span>
        <span>{((Math.max(bboxWidth, bboxHeight) / imageWidth) * 100).toFixed(1)}% longest side</span>
      </div>
    </div>
  );
}

function DuplicateRules() {
  return (
    <section className="duplicate-rules">
      <h2>Duplicate Rules</h2>
      <ul>
        <li><strong>source_url</strong>: skipped when the candidate source URL already exists in metadata. Strong, but visually reviewable.</li>
        <li><strong>md5</strong>: skipped when the candidate file hash exactly matches an existing image.</li>
        <li><strong>phash</strong>: skipped when perceptual-hash distance is less than or equal to the configured threshold.</li>
        <li><strong>filename_collision</strong>: skipped when the generated target filename already exists.</li>
        <li><strong>weak_signal</strong>: same dimensions and similar file size. Warning-only unless paired with source URL, MD5, or pHash.</li>
      </ul>
    </section>
  );
}

function DuplicateReview({ details, busy, onForceIngest }) {
  if (!details.length) return null;
  return (
    <section className="duplicate-review">
      <h2>Duplicate Review</h2>
      <p className="muted">Automatic skipping remains enabled. Use force ingest only after visually checking the candidate against the matched image.</p>
      <div className="duplicate-cards">
        {details.map((detail, index) => (
          <article className="duplicate-card" key={`${detail.candidate_path || index}:${detail.matched_image_id || detail.matched_filename}`}>
            <div className="duplicate-images">
              <figure>
                <img src={detail.candidate_preview_url} alt="" loading="lazy" />
                <figcaption>Candidate</figcaption>
              </figure>
              <figure>
                {detail.matched_preview_url ? <img src={detail.matched_preview_url} alt="" loading="lazy" /> : <div className="missing-preview">No preview</div>}
                <figcaption>Matched existing</figcaption>
              </figure>
            </div>
            <div className="duplicate-fields">
              <div><label>candidate</label><strong>{detail.candidate_filename || detail.candidate_path || 'unknown'}</strong></div>
              <div><label>matched filename</label><strong>{detail.matched_filename || 'unknown'}</strong></div>
              <div><label>matched stage</label><strong>{detail.matched_stage || 'unknown'}</strong></div>
              <div><label>rule</label><strong>{detail.duplicate_rule || detail.duplicate_reason || 'unknown'}</strong></div>
              <div><label>source URL</label><strong>{detail.candidate_source_url || detail.candidate_url || 'unknown'}</strong></div>
              <div><label>matched image_id</label><strong>{detail.matched_image_id || 'unknown'}</strong></div>
              <div><label>pHash distance</label><strong>{detail.phash_distance ?? 'n/a'}{detail.hash_threshold !== undefined ? ` / threshold ${detail.hash_threshold}` : ''}</strong></div>
            </div>
            {detail.force_ingested ? (
              <div className="notice compact-notice">Force ingested as {detail.force_ingested_filename || 'review image'}.</div>
            ) : (
              <button className="danger" disabled={busy || !detail.candidate_path} onClick={() => onForceIngest(detail)}>
                Force ingest to Review
              </button>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

function RunSummary({ result, busy, onForceIngest }) {
  if (!result) {
    return <p className="muted">No collection run has been started from this panel yet.</p>;
  }
  const summary = result.summary || {};
  const ingest = result.ingest_stats || {};
  const duplicateDetails = result.duplicate_details || [];
  return (
    <section className="collection-summary">
      <h2><CheckCircle2 size={17} /> Last Run Summary</h2>
      <div className="collection-metrics">
        <SummaryMetric label="URLs found" value={summary.urls_found} />
        <SummaryMetric label="Downloaded" value={summary.downloaded} />
        <SummaryMetric label="Failed" value={summary.failed} />
        <SummaryMetric label="Accepted into review" value={summary.accepted_into_review} />
        <SummaryMetric label="Duplicates skipped" value={summary.duplicates_skipped} />
        <SummaryMetric label="Low-res/corrupt skipped" value={summary.low_res_or_corrupt_skipped} />
        <SummaryMetric label="Weak-signal warnings" value={summary.weak_signal_warnings} />
      </div>
      <div className="script-command">staging: {result.staging_dir || 'unknown'}</div>
      <div className="script-command">review destination: {result.review_dir || 'data/images/review'}</div>
      <div className="script-command">scraper wrote metadata directly: {result.scraper_wrote_metadata ? 'yes' : 'no'}</div>
      <details>
        <summary>Ingest detail</summary>
        <pre>{JSON.stringify(ingest, null, 2)}</pre>
      </details>
      {duplicateDetails.length ? (
        <details>
          <summary>Duplicate and weak-signal JSON ({result.duplicate_detail_count})</summary>
          <pre>{JSON.stringify(duplicateDetails.slice(0, 20), null, 2)}</pre>
        </details>
      ) : null}
      <DuplicateReview details={duplicateDetails} busy={busy} onForceIngest={onForceIngest} />
    </section>
  );
}

export default function ImageCollectionPanel({
  config,
  lastRun,
  synthetic,
  state,
  busy,
  onSuggest,
  suggestions,
  onRun,
  onGenerateSynthetic,
  onPreviewSyntheticTransforms,
  syntheticTransformPreview,
  onSyntheticDecision,
  onCleanSyntheticCutouts,
  onCleanSyntheticCutout,
  onResetSyntheticCutout,
  onPreviewSyntheticCleanup,
  syntheticCleanupPreview,
  onRefreshSynthetic,
  onForceIngest,
}) {
  const [activeTab, setActiveTab] = useState('scrape');
  const [category, setCategory] = useState('positive');
  const [queryText, setQueryText] = useState('');
  const [maxImages, setMaxImages] = useState(2);
  const [slowMode, setSlowMode] = useState(false);
  const [prompt, setPrompt] = useState('');
  const [provider, setProvider] = useState('None');
  const [syntheticCount, setSyntheticCount] = useState(25);
  const [scaleMin, setScaleMin] = useState(4);
  const [scaleMax, setScaleMax] = useState(18);
  const [scalePreset, setScalePreset] = useState('uav_medium');
  const [blurMax, setBlurMax] = useState(1.2);
  const [noise, setNoise] = useState(true);
  const [shadow, setShadow] = useState(true);
  const [perspectiveWarp, setPerspectiveWarp] = useState(true);
  const [partialOcclusion, setPartialOcclusion] = useState(false);
  const [backgroundCategory, setBackgroundCategory] = useState('any');
  const [objectsPerImage, setObjectsPerImage] = useState(1);
  const [noiseStrength, setNoiseStrength] = useState(7);
  const [shadowStrength, setShadowStrength] = useState(65);
  const [shadowBlurMax, setShadowBlurMax] = useState(8);
  const [perspectiveStrength, setPerspectiveStrength] = useState(8);
  const [colorJitter, setColorJitter] = useState(12);
  const [hueJitter, setHueJitter] = useState(8);
  const [alphaThreshold, setAlphaThreshold] = useState(16);
  const [cutoutPadding, setCutoutPadding] = useState(8);
  const [selectedCutout, setSelectedCutout] = useState('');
  const [cutoutFilter, setCutoutFilter] = useState('flagged');
  const [selectedSynthetic, setSelectedSynthetic] = useState(new Set());
  const [syntheticLightbox, setSyntheticLightbox] = useState(null);
  const [showTransformPreview, setShowTransformPreview] = useState(false);

  useEffect(() => {
    const defaults = config?.queries?.[category] || [];
    setQueryText(defaults.slice(0, 4).join('\n'));
  }, [category, config]);

  useEffect(() => {
    if (config?.defaults?.max_images_per_query) {
      setMaxImages(Math.min(config.defaults.max_images_per_query, 2));
    }
  }, [config]);

  useEffect(() => {
    if (activeTab !== 'synthetic' || !synthetic?.counts?.foregrounds || !onPreviewSyntheticCleanup) return undefined;
    const timeout = window.setTimeout(() => {
      onPreviewSyntheticCleanup({
        alpha_threshold: Number(alphaThreshold) || 0,
        padding: Number(cutoutPadding) || 0,
      });
    }, 250);
    return () => window.clearTimeout(timeout);
  }, [activeTab, synthetic?.counts?.foregrounds, alphaThreshold, cutoutPadding, onPreviewSyntheticCleanup]);

  const queries = useMemo(() => linesToQueries(queryText), [queryText]);
  const flatSuggestions = useMemo(() => {
    if (!suggestions?.suggestions) return [];
    return Object.entries(suggestions.suggestions).flatMap(([group, items]) => (
      (items || []).map((query) => ({ group, query }))
    ));
  }, [suggestions]);
  const cutoutItems = syntheticCleanupPreview?.items || synthetic?.foreground_previews || [];
  const visibleCutouts = useMemo(() => {
    if (cutoutFilter === 'all') return cutoutItems;
    if (cutoutFilter === 'flagged') return cutoutItems.filter((item) => item.status === 'flagged');
    if (cutoutFilter === 'cleaned') return cutoutItems.filter((item) => item.has_cleaned || item.status === 'cleaned');
    return cutoutItems.filter((item) => item.status === 'good');
  }, [cutoutItems, cutoutFilter]);
  const activeCutout = cutoutItems.find((item) => item.filename === selectedCutout) || visibleCutouts[0] || null;
  const cleanupPayload = {
    alpha_threshold: Number(alphaThreshold) || 0,
    padding: Number(cutoutPadding) || 0,
  };
  const generatedItems = synthetic?.recent_images || [];
  const visibleGeneratedItems = generatedItems.filter((item) => !['rejected', 'promoted'].includes(item.review_status));
  const selectedSyntheticList = visibleGeneratedItems
    .filter((item) => selectedSynthetic.has(item.filename))
    .map((item) => item.filename);

  function updateScalePreset(value) {
    setScalePreset(value);
    if (value === 'uav_high') {
      setScaleMin(1);
      setScaleMax(4);
    } else if (value === 'uav_medium') {
      setScaleMin(3);
      setScaleMax(8);
    } else if (value === 'close_inspection') {
      setScaleMin(8);
      setScaleMax(18);
    }
  }

  function toggleSynthetic(filename) {
    setSelectedSynthetic((current) => {
      const next = new Set(current);
      if (next.has(filename)) next.delete(filename);
      else next.add(filename);
      return next;
    });
  }

  function syntheticSettingsPayload(extra = {}) {
    return {
      scale_min: (Number(scaleMin) || 4) / 100,
      scale_max: (Number(scaleMax) || 18) / 100,
      rotation_min: -180,
      rotation_max: 180,
      blur_max: Number(blurMax) || 0,
      noise,
      scale_preset: scalePreset,
      shadow,
      perspective_warp: perspectiveWarp,
      partial_occlusion: partialOcclusion,
      background_category: backgroundCategory,
      objects_per_image: Number(objectsPerImage) || 1,
      noise_strength: Number(noiseStrength) || 0,
      shadow_strength: Number(shadowStrength) || 0,
      shadow_blur_max: Number(shadowBlurMax) || 0,
      perspective_strength: Number(perspectiveStrength) || 0,
      color_jitter: (Number(colorJitter) || 0) / 100,
      hue_jitter: Number(hueJitter) || 0,
      ...extra,
    };
  }

  function addSuggestion(query) {
    const current = new Set(queries);
    current.add(query);
    setQueryText(Array.from(current).join('\n'));
  }

  return (
    <section className="collection-panel">
      <div className="selected-title">
        <div>
          <h2>Image Collection</h2>
          <p>Collect real images or generate synthetic YOLO-ready positives.</p>
        </div>
      </div>

      <div className="collect-tabs" role="tablist" aria-label="Collect workflows">
        <button className={activeTab === 'scrape' ? 'selected' : ''} onClick={() => setActiveTab('scrape')} role="tab" aria-selected={activeTab === 'scrape'}>
          Web Scrape
        </button>
        <button className={activeTab === 'synthetic' ? 'selected' : ''} onClick={() => setActiveTab('synthetic')} role="tab" aria-selected={activeTab === 'synthetic'}>
          Synthetic Data
        </button>
      </div>

      {activeTab === 'scrape' ? (
        <>
          <div className="export-warning">
            <AlertTriangle size={17} />
            <span>Use small runs first. Query edits here are run-only and do not overwrite config/queries.yaml.</span>
          </div>

          <section className="collection-summary">
            <h2>Collect to Review Continuity</h2>
            <details className="stat-collapse">
              <summary>Last scrape run stats</summary>
              <div className="collection-metrics">
                <SummaryMetric label="URLs found" value={state?.collect?.last_run_urls_found || 0} />
                <SummaryMetric label="Downloaded" value={state?.collect?.last_run_downloaded || 0} />
                <SummaryMetric label="Failed" value={state?.collect?.last_run_failed || 0} />
                <SummaryMetric label="Accepted into Review" value={state?.collect?.last_run_accepted_into_review || 0} />
                <SummaryMetric label="Duplicates skipped" value={state?.collect?.last_run_duplicates_skipped || 0} />
                <SummaryMetric label="Weak warnings" value={state?.collect?.last_run_weak_warnings || 0} />
              </div>
            </details>
            <details className="stat-collapse">
              <summary>Total collection stats</summary>
              <div className="collection-metrics">
                <SummaryMetric label="Scrape runs" value={state?.collect?.total_scrape_runs || 0} />
                <SummaryMetric label="URLs found" value={state?.collect?.total_urls_found_across_runs || 0} />
                <SummaryMetric label="Downloaded" value={state?.collect?.total_downloaded_across_runs || 0} />
                <SummaryMetric label="Accepted into Review" value={state?.collect?.total_accepted_into_review_across_runs || 0} />
                <SummaryMetric label="Duplicates skipped" value={state?.collect?.total_duplicates_skipped_across_runs || 0} />
              </div>
            </details>
            <div className="collection-metrics">
              <SummaryMetric label="Current Review folder files" value={state?.review?.folder_counts?.review ?? 0} />
              <SummaryMetric label="Metadata review records" value={state?.review?.metadata_stage_counts?.review ?? 0} />
              <SummaryMetric label="Consistency" value={!state ? 'loading' : (state.review.folder_counts.review === state.review.metadata_stage_counts.review ? 'match' : 'mismatch')} />
            </div>
            <p className="muted">
              If the last run accepted images but the current Review queue is lower, those images may already have been curated or rejected.
            </p>
          </section>

          <div className="collection-layout">
            <section className="collection-card">
              <h2><Search size={17} /> Scrape + Ingest</h2>
              <div className="collection-form">
                <label>
                  Backend
                  <input value={config?.backend || 'bing'} readOnly />
                </label>
                <label>
                  Category
                  <select value={category} onChange={(event) => setCategory(event.target.value)}>
                    {CATEGORIES.map((item) => <option key={item} value={item}>{item}</option>)}
                  </select>
                </label>
                <label>
                  Max images per query
                  <input
                    type="number"
                    min="1"
                    max="50"
                    value={maxImages}
                    onChange={(event) => setMaxImages(event.target.value)}
                  />
                </label>
                <label className="overwrite-toggle">
                  <input type="checkbox" checked={slowMode} onChange={(event) => setSlowMode(event.target.checked)} />
                  Slow mode
                </label>
              </div>
              <label className="query-editor">
                Queries for this run
                <textarea value={queryText} onChange={(event) => setQueryText(event.target.value)} rows={8} />
              </label>
              <button
                className="primary"
                disabled={busy || queries.length === 0}
                onClick={() => onRun({
                  category,
                  queries,
                  max_images_per_query: Number(maxImages) || 1,
                  slow_mode: slowMode,
                  backend: config?.backend || 'bing',
                })}
              >
                {busy ? <Loader2 size={16} className="spin" /> : <Search size={16} />}
                Run scrape + ingest
              </button>
              <p className="muted">Accepted images enter Review. Nothing is auto-curated.</p>
            </section>

            <section className="collection-card">
              <h2><Sparkles size={17} /> Query Assistant</h2>
              <div className="collection-form">
                <label>
                  Provider
                  <select value={provider} onChange={(event) => setProvider(event.target.value)}>
                    <option value="None">Rule-based</option>
                    <option value="OpenAI">OpenAI if key exists</option>
                    <option value="Gemini">Gemini if key exists</option>
                    <option value="Local">Local API</option>
                  </select>
                </label>
              </div>
              <label className="query-editor">
                Target description
                <textarea value={prompt} onChange={(event) => setPrompt(event.target.value)} rows={4} />
              </label>
              <button disabled={busy} onClick={() => onSuggest({ category, prompt, provider })}>
                {busy ? <Loader2 size={16} className="spin" /> : <Sparkles size={16} />}
                Suggest queries
              </button>
              {suggestions ? <p className="muted">Mode: {suggestions.mode}</p> : null}
              <div className="suggestion-list">
                {flatSuggestions.map(({ group, query }) => (
                  <button key={`${group}:${query}`} onClick={() => addSuggestion(query)}>
                    <Plus size={14} />
                    <span>{query}</span>
                    <small>{group}</small>
                  </button>
                ))}
              </div>
            </section>
          </div>
          <DuplicateRules />
          <RunSummary result={lastRun} busy={busy} onForceIngest={onForceIngest} />
        </>
      ) : null}

      {activeTab === 'synthetic' ? (
        <section className="synthetic-panel">
          <div className="synthetic-status-grid">
            <SummaryMetric label="Vape cutouts" value={synthetic?.counts?.foregrounds ?? 0} />
            <SummaryMetric label="Backgrounds" value={synthetic?.counts?.backgrounds ?? 0} />
            <SummaryMetric label="Generated images" value={synthetic?.counts?.generated_images ?? 0} />
          </div>
          <div className="export-warning">
            <AlertTriangle size={17} />
            <span>Synthetic images stay separate from curated real data. Review them before using them in training experiments.</span>
          </div>
          <section className="collection-card">
            <h2><Images size={17} /> Object Paste Generator</h2>
            <div className="script-command">cutouts: {synthetic?.paths?.foregrounds || 'data/synthetic/foregrounds/vape_cutouts'}</div>
            <div className="script-command">cleaned cutouts: {synthetic?.paths?.cleaned_foregrounds || 'data/synthetic/foregrounds/vape_cutouts_cleaned'}</div>
            <div className="script-command">backgrounds: {synthetic?.paths?.backgrounds || 'data/synthetic/backgrounds'}</div>
            <div className="script-command">output: {synthetic?.paths?.generated_images || 'data/synthetic/generated/images'}</div>
            <div className="cutout-workflow">
              <div className="cutout-workflow-head">
                <div>
                  <h3>Cutout cleanup preview</h3>
                  <p>{synthetic?.foreground_quality?.risk_count ?? 0} of {synthetic?.foreground_quality?.count ?? 0} cutout(s) are flagged. Preview changes before writing cleaned copies.</p>
                </div>
                <div className="cutout-status-pills">
                  <span>Good {syntheticCleanupPreview?.counts?.good ?? 0}</span>
                  <span>Flagged {syntheticCleanupPreview?.counts?.flagged ?? synthetic?.foreground_quality?.risk_count ?? 0}</span>
                  <span>Cleaned {syntheticCleanupPreview?.counts?.cleaned ?? synthetic?.counts?.cleaned_foregrounds ?? 0}</span>
                </div>
              </div>

              <div className="cutout-help-grid">
                <span>Checkerboard = transparent.</span>
                <span>The box is computed from non-transparent pixels.</span>
                <span>Default threshold 16 is a safe starting point for faint stains.</span>
                <span>Default padding 8 keeps a small buffer so the vape is not clipped.</span>
              </div>

              <div className="collection-form synthetic-form">
                <label>
                  Alpha threshold
                  <input type="number" min="0" max="254" value={alphaThreshold} onChange={(event) => setAlphaThreshold(event.target.value)} />
                </label>
                <label>
                  Padding px
                  <input type="number" min="0" max="80" value={cutoutPadding} onChange={(event) => setCutoutPadding(event.target.value)} />
                </label>
              </div>

              <div className="cutout-filter-tabs" role="tablist" aria-label="Cutout status filter">
                {[
                  ['flagged', 'Flagged'],
                  ['all', 'All'],
                  ['cleaned', 'Cleaned'],
                  ['good', 'Good'],
                ].map(([value, label]) => (
                  <button key={value} className={cutoutFilter === value ? 'selected' : ''} onClick={() => setCutoutFilter(value)}>
                    {label}
                  </button>
                ))}
              </div>

              <div className="cutout-review-layout">
                <div className="cutout-list">
                  {visibleCutouts.map((item) => (
                    <button
                      key={item.filename}
                      className={activeCutout?.filename === item.filename ? 'selected' : ''}
                      onClick={() => setSelectedCutout(item.filename)}
                    >
                      <strong>{item.filename}</strong>
                      <span className={`cutout-state ${item.status || (item.has_cleaned ? 'cleaned' : 'good')}`}>
                        {item.status || (item.has_cleaned ? 'cleaned' : 'good')}
                      </span>
                    </button>
                  ))}
                  {!visibleCutouts.length ? <div className="empty-cutouts">No cutouts in this filter.</div> : null}
                </div>

                <div className="cutout-detail">
                  {activeCutout ? (
                    <>
                      <div className="cutout-detail-title">
                        <div>
                          <h3>{activeCutout.filename}</h3>
                          <p>{activeCutout.has_cleaned ? 'Generation will use the cleaned copy for this cutout.' : 'Generation will use the original unless you save a cleaned copy.'}</p>
                        </div>
                        <span className={`cutout-state ${activeCutout.status || (activeCutout.has_cleaned ? 'cleaned' : 'good')}`}>
                          {activeCutout.status || (activeCutout.has_cleaned ? 'cleaned' : 'good')}
                        </span>
                      </div>
                      <div className="split-actions cutout-actions-top">
                        <button
                          className="primary"
                          disabled={busy || !activeCutout.filename}
                          onClick={() => onCleanSyntheticCutout?.(activeCutout.filename, cleanupPayload)}
                        >
                          <Sparkles size={16} /> Clean selected cutout
                        </button>
                        <button
                          disabled={busy || !synthetic?.counts?.foregrounds}
                          onClick={() => onCleanSyntheticCutouts?.(cleanupPayload)}
                        >
                          Clean all flagged
                        </button>
                        <button
                          className="danger"
                          disabled={busy || !activeCutout.has_cleaned}
                          onClick={() => onResetSyntheticCutout?.(activeCutout.filename, cleanupPayload)}
                        >
                          Reset cleaned copy
                        </button>
                      </div>
                      <div className="cutout-comparison-grid">
                        <CutoutBoxPreview
                          title="Original"
                          src={activeCutout.original?.file_url || activeCutout.file_url}
                          width={activeCutout.original?.width || activeCutout.quality?.width}
                          height={activeCutout.original?.height || activeCutout.quality?.height}
                          bbox={activeCutout.original?.bbox}
                        />
                        <CutoutBoxPreview
                          title="Cleaned preview"
                          src={activeCutout.preview?.file_url || activeCutout.cleaned_file_url}
                          width={activeCutout.preview?.width}
                          height={activeCutout.preview?.height}
                          bbox={activeCutout.preview?.bbox}
                          emptyText="Preview loading"
                        />
                      </div>
                    </>
                  ) : (
                    <p className="muted">No cutout selected.</p>
                  )}
                </div>
              </div>
            </div>
            <div className="synthetic-settings-head">
              <h3>Synthetic run settings</h3>
              <p>Scale controls the vape's longest side compared with the background image width. Current default means roughly 4% to 18% of the image width. Blur and light noise make the paste less crisp.</p>
            </div>
            <div className="synthetic-control-surface">
              <label>
                Images to generate
                <input type="number" min="1" max="500" value={syntheticCount} onChange={(event) => setSyntheticCount(event.target.value)} />
              </label>
              <label>
                Scale preset
                <select value={scalePreset} onChange={(event) => updateScalePreset(event.target.value)}>
                  <option value="uav_high">UAV high</option>
                  <option value="uav_medium">UAV medium</option>
                  <option value="close_inspection">Close inspection</option>
                  <option value="custom">Custom</option>
                </select>
              </label>
              <label>
                Background category
                <select value={backgroundCategory} onChange={(event) => setBackgroundCategory(event.target.value)}>
                  <option value="any">Any</option>
                  <option value="pavement">Pavement</option>
                  <option value="grass">Grass</option>
                  <option value="curb_road">Curb / road</option>
                  <option value="far_uav">Far / UAV</option>
                </select>
              </label>
              <RangeControl label="Min vape size" value={scaleMin} min="1" max="80" suffix="%" onChange={(value) => { setScalePreset('custom'); setScaleMin(value); }} />
              <RangeControl label="Max vape size" value={scaleMax} min="1" max="95" suffix="%" onChange={(value) => { setScalePreset('custom'); setScaleMax(value); }} />
              <RangeControl label="Objects per image" value={objectsPerImage} min="1" max="3" onChange={setObjectsPerImage} />
              <RangeControl label="Max blur" value={blurMax} min="0" max="8" step="0.1" suffix="px" onChange={setBlurMax} />
              <label className="overwrite-toggle">
                <input type="checkbox" checked={noise} onChange={(event) => setNoise(event.target.checked)} />
                Light noise
              </label>
              <RangeControl label="Noise strength" value={noiseStrength} min="0" max="20" onChange={setNoiseStrength} disabled={!noise} />
              <label className="overwrite-toggle">
                <input type="checkbox" checked={shadow} onChange={(event) => setShadow(event.target.checked)} />
                Shadow
              </label>
              <RangeControl label="Shadow strength" value={shadowStrength} min="0" max="100" onChange={setShadowStrength} disabled={!shadow} />
              <RangeControl label="Shadow blur" value={shadowBlurMax} min="0" max="20" step="0.5" suffix="px" onChange={setShadowBlurMax} disabled={!shadow} />
              <label className="overwrite-toggle">
                <input type="checkbox" checked={perspectiveWarp} onChange={(event) => setPerspectiveWarp(event.target.checked)} />
                Perspective warp
              </label>
              <RangeControl label="Perspective strength" value={perspectiveStrength} min="0" max="20" step="0.5" suffix="%" onChange={setPerspectiveStrength} disabled={!perspectiveWarp} />
              <label className="overwrite-toggle">
                <input type="checkbox" checked={partialOcclusion} onChange={(event) => setPartialOcclusion(event.target.checked)} />
                Partial occlusion
              </label>
              <RangeControl label="Colour jitter" value={colorJitter} min="0" max="50" suffix="%" onChange={setColorJitter} />
              <RangeControl label="Hue shift" value={hueJitter} min="0" max="45" suffix="deg" onChange={setHueJitter} />
            </div>
            <div className="split-actions">
              <button
                className="primary"
                disabled={busy || !synthetic?.ready}
                onClick={() => onGenerateSynthetic(syntheticSettingsPayload({
                  count: Number(syntheticCount) || 1,
                }))}
              >
                {busy ? <Loader2 size={16} className="spin" /> : <Sparkles size={16} />}
                Generate synthetic run
              </button>
              <button
                disabled={busy || !synthetic?.ready || !onPreviewSyntheticTransforms}
                onClick={async () => {
                  setShowTransformPreview(true);
                  await onPreviewSyntheticTransforms?.(syntheticSettingsPayload({ limit: 8 }));
                }}
              >
                <Images size={16} /> Transform preview
              </button>
              <button disabled={busy} onClick={onRefreshSynthetic}>
                <RefreshCcw size={16} /> Refresh assets
              </button>
            </div>
            {showTransformPreview ? (
              <div className="transform-preview-panel">
                <div className="panel-title-row">
                  <div>
                    <h3>Transform Preview</h3>
                    <p className="muted">Baseline cutout beside the current slider settings. These previews are temporary and are not added to the dataset.</p>
                  </div>
                  <button onClick={() => setShowTransformPreview(false)}>Hide</button>
                </div>
                {syntheticTransformPreview?.items?.length ? (
                  <div className="transform-preview-grid">
                    {syntheticTransformPreview.items.map((item) => (
                      <article key={item.filename}>
                        <div className="transform-preview-pair">
                          <figure>
                            <img src={item.baseline?.image_data_url} alt="" />
                            <figcaption>Baseline</figcaption>
                          </figure>
                          <figure>
                            <img src={item.current?.image_data_url} alt="" />
                            <figcaption>Current sliders</figcaption>
                          </figure>
                        </div>
                        <div className="transform-preview-caption">
                          <strong>{item.filename}</strong>
                          <span>{item.uses_cleaned_copy ? 'using cleaned cutout' : 'using original cutout'}</span>
                        </div>
                      </article>
                    ))}
                  </div>
                ) : (
                  <p className="muted">Click Transform preview to render large before/after cutout comparisons.</p>
                )}
              </div>
            ) : null}
            {!synthetic?.ready ? <p className="muted">Add transparent vape PNGs and empty backgrounds to enable generation.</p> : null}
          </section>
          <section className="collection-summary">
            <div className="selected-title synthetic-review-title">
              <div>
                <h2>Synthetic Review</h2>
                {synthetic?.latest_run ? <p className="muted">Run {synthetic.latest_run.run_id}: {visibleGeneratedItems.length} pending of {synthetic?.counts?.generated_images ?? synthetic.latest_run.generated} generated. Promote good samples or use the X to remove weak ones from this grid.</p> : <p className="muted">No synthetic run yet.</p>}
              </div>
              <div className="metadata-actions">
                <button disabled={busy || selectedSyntheticList.length !== 1} onClick={() => onSyntheticDecision?.('promote', selectedSyntheticList[0])}>Promote selected</button>
                <button disabled={busy || !visibleGeneratedItems.length} onClick={() => onSyntheticDecision?.('promote_visible', visibleGeneratedItems.map((item) => item.filename))}>Promote all visible</button>
                <button disabled={busy || selectedSyntheticList.length !== 1} onClick={() => onSyntheticDecision?.('reset', selectedSyntheticList[0])}>Reset decision</button>
              </div>
            </div>
            <div className="synthetic-preview-grid">
              {visibleGeneratedItems.map((item) => (
                <figure key={item.filename} className={selectedSynthetic.has(item.filename) ? 'selected' : ''}>
                  <button className="synthetic-select" type="button" onClick={() => toggleSynthetic(item.filename)}>
                    <span className={`cutout-state ${item.review_status || 'generated'}`}>{item.review_status || 'generated'}</span>
                    <span>{selectedSynthetic.has(item.filename) ? 'Selected' : 'Select'}</span>
                  </button>
                  <button
                    className="synthetic-reject-x"
                    type="button"
                    disabled={busy}
                    title={`Reject ${item.filename}`}
                    aria-label={`Reject ${item.filename}`}
                    onClick={(event) => {
                      event.stopPropagation();
                      setSelectedSynthetic((current) => {
                        const next = new Set(current);
                        next.delete(item.filename);
                        return next;
                      });
                      onSyntheticDecision?.('reject', item.filename);
                    }}
                  >
                    <X size={16} />
                  </button>
                  <button
                    className="synthetic-thumb-button"
                    type="button"
                    onClick={() => setSyntheticLightbox(item)}
                    aria-label={`Open ${item.filename}`}
                  >
                    <img src={item.file_url} alt="" loading="lazy" />
                  </button>
                  <figcaption>
                    <strong>{item.filename}</strong>
                    <span>{item.label_path ? 'YOLO label ready' : 'label missing'}</span>
                  </figcaption>
                </figure>
              ))}
            </div>
            {syntheticLightbox ? (
              <div className="image-lightbox" role="dialog" aria-modal="true" aria-label="Synthetic image preview" onClick={() => setSyntheticLightbox(null)}>
                <div className="image-lightbox-card synthetic-lightbox-card" onClick={(event) => event.stopPropagation()}>
                  <div className="panel-title-row">
                    <div>
                      <h2>{syntheticLightbox.filename}</h2>
                      <p className="muted">{syntheticLightbox.review_status || 'generated'} · {syntheticLightbox.label_path ? 'YOLO label ready' : 'label missing'}</p>
                    </div>
                    <button onClick={() => setSyntheticLightbox(null)}>Close</button>
                  </div>
                  <div className="synthetic-lightbox-layout">
                    <img src={syntheticLightbox.file_url} alt={syntheticLightbox.filename} />
                    <SyntheticObjectZoom item={syntheticLightbox} />
                  </div>
                </div>
              </div>
            ) : null}
          </section>
        </section>
      ) : null}
    </section>
  );
}
