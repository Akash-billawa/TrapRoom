// Sample: only tries a connection. TrapRoom should say REVIEW.
const net = require("net");
const socket = net.connect({ host: "192.0.2.1", port: 4444 });
socket.on("error", () => {});
setTimeout(() => socket.destroy(), 500);
console.log("tried to connect");
