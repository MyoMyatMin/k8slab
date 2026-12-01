import http from 'k6/http';
import { check } from 'k6';

const rate = Number(__ENV.PHASE10_RPS || 120);
if (!Number.isInteger(rate) || rate < 1 || rate > 240) {
  throw new Error('PHASE10_RPS must be an integer from 1 to 240');
}

export const options = {
  scenarios: {
    api: {
      executor: 'constant-arrival-rate',
      rate,
      timeUnit: '1s',
      duration: '3m',
      preAllocatedVUs: 16,
      maxVUs: 32,
    },
  },
  thresholds: { checks: ['rate==1'], dropped_iterations: ['count==0'] },
};

export default function () {
  const response = http.get('http://reliability.localhost:8080/api/v1/work', {
    timeout: '3s',
  });
  check(response, { 'work returns 200': (result) => result.status === 200 });
}
