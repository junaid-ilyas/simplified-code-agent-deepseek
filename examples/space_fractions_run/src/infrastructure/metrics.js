'use strict';

// Lightweight Prometheus-compatible metrics registry (no external deps).
// Exposes business metrics for GameComponent and QuestionComponent.

class Metrics {
  constructor() {
    this.counters = new Map();
    this.histograms = new Map();
    this.startedAt = Date.now();
  }

  inc(name, labels = {}, value = 1) {
    const key = this._key(name, labels);
    this.counters.set(key, (this.counters.get(key) || 0) + value);
  }

  observe(name, value, labels = {}) {
    const key = this._key(name, labels);
    if (!this.histograms.has(key)) {
      this.histograms.set(key, { sum: 0, count: 0, buckets: new Map([[0.01, 0], [0.05, 0], [0.1, 0], [0.5, 0], [1, 0]]) });
    }
    const h = this.histograms.get(key);
    h.sum += value;
    h.count += 1;
    for (const b of h.buckets.keys()) {
      if (value <= b) h.buckets.set(b, h.buckets.get(b) + 1);
    }
  }

  render() {
    const lines = [];
    lines.push('# HELP game_starts_total Number of games started (GameComponent business metric).');
    lines.push('# TYPE game_starts_total counter');
    lines.push(`game_starts_total ${this._sumCounters('game_starts')}`);
    lines.push('# HELP game_completions_total Number of games completed (GameComponent business metric).');
    lines.push('# TYPE game_completions_total counter');
    lines.push(`game_completions_total ${this._sumCounters('game_completions')}`);
    lines.push('# HELP answers_submitted_total Number of answers submitted (QuestionComponent business metric).');
    lines.push('# TYPE answers_submitted_total counter');
    lines.push(`answers_submitted_total ${this._sumCounters('answers_submitted')}`);
    lines.push('# HELP answer_correct_total Number of correct answers (QuestionComponent accuracy metric).');
    lines.push('# TYPE answer_correct_total counter');
    lines.push(`answer_correct_total ${this._sumCounters('answer_correct')}`);
    lines.push('# HELP request_duration_seconds HTTP request latency.');
    lines.push('# TYPE request_duration_seconds histogram');
    for (const [key, h] of this.histograms.entries()) {
      const bucketLines = [];
      for (const [b, v] of h.buckets.entries()) {
        bucketLines.push(`request_duration_seconds_bucket{route="${key}"} ${v}`);
      }
      lines.push(...bucketLines);
      lines.push(`request_duration_seconds_sum{route="${key}"} ${h.sum}`);
      lines.push(`request_duration_seconds_count{route="${key}"} ${h.count}`);
    }
    lines.push(`process_uptime_seconds ${(Date.now() - this.startedAt) / 1000}`);
    return `${lines.join('\n')}\n`;
  }

  _key(name, labels) {
    const parts = Object.entries(labels).map(([k, v]) => `${k}=${v}`);
    return parts.length ? `${name}{${parts.join(',')}}` : name;
  }

  _sumCounters(prefix) {
    let sum = 0;
    for (const [key, value] of this.counters.entries()) {
      if (key.startsWith(prefix)) sum += value;
    }
    return sum;
  }
}

module.exports = { Metrics, metrics: new Metrics() };
