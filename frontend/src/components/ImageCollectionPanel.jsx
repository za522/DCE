import { AlertTriangle, CheckCircle2, Loader2, Plus, Search, Sparkles } from 'lucide-react';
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
  state,
  busy,
  onSuggest,
  suggestions,
  onRun,
  onForceIngest,
}) {
  const [category, setCategory] = useState('positive');
  const [queryText, setQueryText] = useState('');
  const [maxImages, setMaxImages] = useState(2);
  const [slowMode, setSlowMode] = useState(false);
  const [prompt, setPrompt] = useState('');
  const [provider, setProvider] = useState('None');

  useEffect(() => {
    const defaults = config?.queries?.[category] || [];
    setQueryText(defaults.slice(0, 4).join('\n'));
  }, [category, config]);

  useEffect(() => {
    if (config?.defaults?.max_images_per_query) {
      setMaxImages(Math.min(config.defaults.max_images_per_query, 2));
    }
  }, [config]);

  const queries = useMemo(() => linesToQueries(queryText), [queryText]);
  const flatSuggestions = useMemo(() => {
    if (!suggestions?.suggestions) return [];
    return Object.entries(suggestions.suggestions).flatMap(([group, items]) => (
      (items || []).map((query) => ({ group, query }))
    ));
  }, [suggestions]);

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
          <p>Scrape candidates to staging, then ingest accepted images into Review.</p>
        </div>
      </div>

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
    </section>
  );
}
