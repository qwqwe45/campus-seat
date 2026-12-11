import http from 'k6/http';
import { check } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const successful = new Rate('campus_success');
const cacheHits = new Rate('campus_cache_hit');
const successLatency = new Trend('campus_success_duration', true);
const base = String(__ENV.BASE_URL || '');
const target = Number(__ENV.TARGET_RPS || 30);
const duration = __ENV.DURATION || '60s';

const match = /^https:\/\/(\d{1,3}(?:\.\d{1,3}){3})$/.exec(base);
const octets = match ? match[1].split('.').map(Number) : [];
const [a, b] = octets;
const privateIP = octets.every((part) => part <= 255) &&
  (a === 10 || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168));
if (!privateIP || !Number.isInteger(target) || target < 1 || target > 300) {
  throw new Error('Use your lab edge HTTPS private IP and a rate between 1 and 300 RPS.');
}

const tag = __ENV.RUN_TAG || 'campus-seat';
export const options = {
  scenarios: {
    steady: {
      executor: 'constant-arrival-rate',
      rate: target,
      timeUnit: '1s',
      duration,
      preAllocatedVUs: Math.max(5, Math.ceil(target / 2)),
      maxVUs: Math.max(10, target * 2),
    },
  },
  tags: { experiment: tag },
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

export function setup() {
  const response = http.get(`${base}/healthz`, { timeout: '3s' });
  if (response.status !== 200 || response.headers['X-Lab-Edge'] !== 'CampusSeat') {
    throw new Error('Target did not identify itself as the CampusSeat lab.');
  }
}

export default function () {
  const response = http.get(`${base}/api/rooms`, { timeout: '3s' });
  const ok = check(response, {
    'status 200 and expected edge': (r) => r.status === 200 && r.headers['X-Lab-Edge'] === 'CampusSeat',
    'body contains seats': (r) => {
      try {
        return r.json('rooms').length > 0;
      } catch {
        return false;
      }
    },
  });
  successful.add(ok);
  if (ok) successLatency.add(response.timings.duration);
  if (response.headers['X-Cache']) cacheHits.add(response.headers['X-Cache'] === 'HIT');
}

export function handleSummary(data) {
  return { stdout: JSON.stringify(data, null, 2) + '\n' };
}
