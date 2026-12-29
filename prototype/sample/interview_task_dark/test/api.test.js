"use strict";
// Small checks for the expense store. Run with: npm test
const assert = require("node:assert");
const store = require("../src/store.js");

const one = store.add("coffee", 3.5);
assert.strictEqual(one.name, "coffee");
assert.strictEqual(one.amount, 3.5);
assert.strictEqual(store.list().length, 1);

store.add("bus", 1.25);
assert.strictEqual(store.total(), 4.75);

assert.strictEqual(store.remove(one.id), true);
assert.strictEqual(store.list().length, 1);
assert.strictEqual(store.remove("no-such-id"), false);

console.log("expense tests passed");
