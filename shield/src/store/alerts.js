// Alert log — append-only JSONL on disk + in-memory tail.
// Swap writeLine() for a MongoDB/Postgres insert when you wire a DB.
const fs = require('fs');
const path = require('path');

const LOG_PATH = process.env.ALERT_LOG || path.join(__dirname, '../../alerts.jsonl');
const tail = [];

function log(alert) {
  const record = { ...alert, id: `alrt-${Date.now()}-${Math.random().toString(36).slice(2,7)}`, at: new Date().toISOString() };
  tail.push(record);
  if (tail.length > 200) tail.shift();
  fs.appendFile(LOG_PATH, JSON.stringify(record) + '\n', () => {});
  return record;
}

function recent(n = 50) { return tail.slice(-n); }

module.exports = { log, recent };
