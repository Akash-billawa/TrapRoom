"use strict";
// Small checks for the to-do store. Run with: npm test
const assert = require("node:assert");
const store = require("../src/store.js");

const one = store.add("buy milk");
assert.strictEqual(one.title, "buy milk");
assert.strictEqual(one.done, false);
assert.strictEqual(store.list().length, 1);

const two = store.add("call the bank");
assert.strictEqual(store.list().length, 2);

assert.strictEqual(store.remove(two.id), true);
assert.strictEqual(store.list().length, 1);
assert.strictEqual(store.remove("no-such-id"), false);

console.log("todo tests passed");
