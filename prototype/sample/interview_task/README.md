# To-do API - internship assignment

A small to-do API. It uses only built-in Node.js modules, so there are no
dependencies. Node.js 22 or later.

## Run it

```
npm install
npm start
```

`npm install` runs `npm run postinstall`. That step does the local setup check
in `scripts/setup-local.js`.

`npm start` starts the API on port 3000 and does a short smoke start, so the
process stops by itself. Set `PORT` to use another port. Remove `--smoke` from
the `start` script to keep the server up.

## Tests

```
npm test
```

## Routes

| Method | Path       | Body              | Result              |
|--------|------------|-------------------|---------------------|
| GET    | /health    | -                 | `{"ok":true}`       |
| GET    | /todos     | -                 | the to-do list      |
| POST   | /todos     | `{"title":"x"}`   | the new item        |
| DELETE | /todos/:id | -                 | `{"removed":true}`  |

The list lives in memory. A restart clears it.
