# 9. Existing work and your angle

Links checked on 28 December 2026. Each one opened and matched the claim in
the table.

| Tool | What it says it does | Link |
|---|---|---|
| RepoCanary | Free MIT scanner. Reads a repository for the signs of fake-interview malware and never runs it. CLI, website and GitHub Action | https://github.com/chriszemmel/repocanary and https://repocanary.com/ |
| GitStrip | Free macOS app. Finds and removes auto-run items (git hooks, editor tasks) and runs a cleaned project in a container. It has a `gitstrip-scan` tool | https://github.com/GitStrip/gitstrip |
| SniffDog | Python command-line tool for take-home folders. Reads the code, never runs it, and explains the result in plain words | https://dev.to/anand240/sniffdog-i-built-my-job-hunting-friend-a-sniffer-dog-that-sniffs-out-malware-in-fake-recruiter-355m (the article links to its GitHub page) |
| RepoShield | Web page. Static rules plus an AI pass on a repository link, with a threat score and a safe inspection plan | https://repo-shield.vercel.app/ |
| OpenSSF Package Analysis | Runs new package releases in a gVisor sandbox and records the files they touch, the addresses they connect to and the commands they run | https://github.com/ossf/package-analysis |

Background on the campaign:

- Atlassian, "From fake interviews to malicious repositories: Disrupting
  Contagious Interview", 21 September 2026:
  https://www.atlassian.com/blog/how-we-build/disrupting-contagious-interview

## Your angle

Most of these **read** the code. TrapRoom **runs** it in a closed room and
shows what it tried to do against fake secrets. OpenSSF Package Analysis also
runs packages, but it is built for package registries, not for one assignment
a student was sent, and it does not use decoy secret files in the home folder.

This is a small project for one case. It is not the first tool in this area,
and the report must not say that.
