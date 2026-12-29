"use strict";
// In-memory expense list.
const { randomUUID } = require("node:crypto");

const items = [];

function list() {
  return items.slice();
}

function add(name, amount) {
  const item = { id: randomUUID(), name: String(name), amount: Number(amount) };
  items.push(item);
  return item;
}

function remove(id) {
  const index = items.findIndex((item) => item.id === id);
  if (index < 0) {
    return false;
  }
  items.splice(index, 1);
  return true;
}

function total() {
  return items.reduce((sum, item) => sum + item.amount, 0);
}

module.exports = { list, add, remove, total };
