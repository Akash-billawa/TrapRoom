# 5. Report screen

Build it with Streamlit after the command-line version works.

```
+------------------------------------------------+
| TrapRoom                        [ HIGH RISK ]  |
+------------------------------------------------+
| Decoys opened   | Connections | Programs       |
|       1         |      1      |      1         |
+------------------------------------------------+
| Timeline                                       |
|  opened .env                                   |
|  tried to connect to 192.0.2.1 port 4444       |
+------------------------------------------------+
| What this means | Download report              |
+------------------------------------------------+
```

## Design rules
- Verdict first, in words and colour (not colour alone)
- Plain sentences, with raw log lines hidden behind "Show evidence"
- One main button: **Run in TrapRoom**

The timeline needs one extra job: keep the order of events (the prototype groups them by type).

Keep the Streamlit page **outside** the sandbox. It should start the container and read its result, and never run project code itself. Have the script print JSON to make that easy.
