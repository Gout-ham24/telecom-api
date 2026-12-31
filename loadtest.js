import http from "k6/http";
import { check } from "k6";

// 200 requests every second for 30 seconds.
export const options = {
  scenarios: {
    ipl: {
      executor: "constant-arrival-rate",
      rate: 200,
      timeUnit: "1s",
      duration: "30s",
      preAllocatedVUs: 50,
      maxVUs: 200,
    },
  },
  thresholds: {
    http_req_duration: ["p(95)<300"],
    http_req_failed: ["rate<0.01"],
  },
};

const searches = ["", "?max_price=300", "?circle_id=1", "?search=kerala"];

export default function () {
  const query = searches[Math.floor(Math.random() * searches.length)];
  const response = http.get(`http://api:8000/plans${query}`);
  check(response, { "status is 200": (r) => r.status === 200 });
}