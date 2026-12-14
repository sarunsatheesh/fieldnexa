const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

test('visit updates have no payment input while billing and historical receipts remain', () => {
  const source = fs.readFileSync(path.join(__dirname, '../src/screens/JobDetailScreen.js'), 'utf8');
  assert.doesNotMatch(source, /updateForm\.collected_amount/);
  assert.doesNotMatch(source, /Amount Collected \(Rs\)/);
  assert.doesNotMatch(source, /updateForm\.(expense|service_charge)|billingForm\.collected_amount/);
  assert.match(source, /job.status === 'complete' && bill === null/);
  assert.match(source, /Number\(update\.collected_amount\)/);
});

test('an unfinished visit records an end event and exposes missing GPS', () => {
  const source = fs.readFileSync(path.join(__dirname, '../src/screens/JobDetailScreen.js'), 'utf8');
  assert.match(source, /hasOpenVisit && \['pending', 'complete'\]\.includes\(updateForm.status\) \? 'end_work'/);
  assert.match(source, /End Visit · Work Pending/);
  assert.match(source, /End Without GPS/);
  assert.match(source, /End location missing/);
});
