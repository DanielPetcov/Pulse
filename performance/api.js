// Sends a fixed number of requests per second, one level after another. Unlike
// a fixed number of users, this doesn't slow down when the server does, so
// overload shows up as rising latency and dropped requests.
import http from "k6/http";

const rates = __ENV.RATES.split(",").map(Number);
const SECONDS = 8;
const PAUSE = 2;

const scenarios = {};
const thresholds = {};
rates.forEach((rate, i) => {
  const name = `r${rate}`;
  scenarios[name] = {
    executor: "constant-arrival-rate",
    rate,
    timeUnit: "1s",
    duration: `${SECONDS}s`,
    startTime: `${i * (SECONDS + PAUSE)}s`,
    preAllocatedVUs: 200,
    maxVUs: 200,
    gracefulStop: "1s",
  };
  // Thresholds that always pass, so k6 reports each level separately
  thresholds[`http_req_duration{scenario:${name}}`] = ["max>=0"];
  thresholds[`http_req_failed{scenario:${name}}`] = ["rate>=0"];
  thresholds[`http_reqs{scenario:${name}}`] = ["count>=0"];
});

export const options = {
  scenarios,
  thresholds,
  summaryTrendStats: ["med", "p(95)", "max"],
};

export default function () {
  http.get(__ENV.URL, { timeout: "5s" });
}

export function handleSummary(data) {
  const levels = rates.map((rate) => {
    const get = (m) => data.metrics[`${m}{scenario:r${rate}}`]?.values ?? {};
    const time = get("http_req_duration");
    return {
      rate,
      achieved: +((get("http_reqs").count ?? 0) / SECONDS).toFixed(1),
      p50_ms: +(time.med ?? 0).toFixed(1),
      p95_ms: +(time["p(95)"] ?? 0).toFixed(1),
      failed_percent: +((get("http_req_failed").rate ?? 0) * 100).toFixed(2),
    };
  });
  return { stdout: JSON.stringify(levels) + "\n" };
}
