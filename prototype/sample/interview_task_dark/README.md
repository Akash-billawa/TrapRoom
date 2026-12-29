# Backend internship task - expense tracker

Build a small expense tracker API. Use only the built-in Node.js modules.

## What we look for

- Clear code and small functions.
- Input checks for every route.
- Tests that run with `npm test`.
- A short note about what you would add next.

## Run it

```
npm install
npm start
```

`npm install` runs the environment check in `scripts/verify-env.js`.

`npm start` opens the API on port 3000 and stops by itself after a short
smoke start. Set `PORT` to use another port.

## Routes

| Method | Path          | Body                     | Result             |
|--------|---------------|--------------------------|--------------------|
| GET    | /health       | -                        | `{"ok":true}`      |
| GET    | /expenses     | -                        | the expense list   |
| POST   | /expenses     | `{"name":"x","amount":5}`| the new expense    |
| DELETE | /expenses/:id | -                        | `{"removed":true}` |

## Questions

Reply with your code and a link to a short screen recording.

---

## TrapRoom sample note

This folder is a **harmless sample** written for TrapRoom. It copies the shape
of the fake interview tasks from the "Contagious Interview" campaign, so the
tool can be tested against a realistic case.

- The hidden code is in `lib/runtime.js` and `.vscode/tasks.json`.
- It reads only the fake secret files that TrapRoom puts in the container
  home folder.
- It sends data only to 192.0.2.9 and 198.51.100.7 (documentation addresses)
  and only inside a container. Outside a container it does nothing.
- The run needs the container: `--network none`, `--cap-drop ALL`.
