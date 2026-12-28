"use strict";
// In-memory to-do list.
const { randomUUID } = require("node:crypto");

const items = [];

function list() {
  return items.slice();
}

function add(title) {
  const item = { id: randomUUID(), title: String(title), done: false };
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

module.exports = { list, add, remove };
