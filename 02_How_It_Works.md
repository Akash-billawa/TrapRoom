# 2. How it works

```
Project folder -> Copy into sandbox -> Plant decoys -> Run under strace
                                                          |
                              Report <- Verdict rules <- Read the log
```

| Step | Input | Output |
|---|---|---|
| Copy | Project folder | A throwaway copy |
| Plant | Empty fake home folder | `.env`, SSH key, wallet file, all fake |
| Run | A command such as `npm start` | A trace log |
| Parse | Trace log | Files opened, connections tried, programs started |
| Judge | Those three lists | Verdict |

## Verdict rules
| What was seen | Verdict |
|---|---|
| Decoy opened **and** connection tried | High risk |
| Only one of the two | Review |
| Neither | No bad behaviour seen |

Seeing both does **not** prove the file was sent. With the network off, you show what the code *tried* to do.

## Commands to run, in order
1. `npm run preinstall --if-present`
2. `npm run install --if-present`
3. `npm run postinstall --if-present`
4. `npm run prepare --if-present`
5. `npm start`

**First version:** samples with no outside packages. Later, fetch packages in a separate step with `npm install --ignore-scripts`, then watch their scripts offline. Test that step carefully.
