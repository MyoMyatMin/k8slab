import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  vus: 2,
  duration: '2m',
  thresholds: { checks: ['rate==1'] },
};

export default function () {
  const base = 'http://reliability.localhost:8080';
  const normal = http.get(`${base}/api/v1/visits`);
  const slow = http.get(`${base}/api/v1/work?delay_ms=250`);
  const failure = http.get(`${base}/api/v1/work?fail=true`, {
    responseCallback: http.expectedStatuses(500),
  });

  check(normal, { 'visits returns 200': (response) => response.status === 200 });
  check(slow, { 'slow work returns 200': (response) => response.status === 200 });
  check(failure, { 'injected failure returns 500': (response) => response.status === 500 });
  sleep(1);
}
