# Upstream research and adapter policy — 15 December 2026

| Host | User discovery route used by COS | Official documentation | Scope caveat |
|---|---|---|---|
| DeepSeek Harness | `$DSH_HOME/skills` or `~/.dsh/skills` | https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md | Active profile/provider and remote execution host may alter discovery; native Cordis bundles are not built here |
| OpenCode | `$XDG_CONFIG_HOME/opencode/skills` or `~/.config/opencode/skills` | https://opencode.ai/docs/skills/ | Other configured roots and precedence may shadow names; V1/V2 differences matter for MCP |
| Claude Code | `~/.claude/skills` | https://code.claude.com/docs/en/skills | Native private plugin marketplaces available; managed settings and cloud differ |
| Codex CLI | `~/.agents/skills` | https://learn.chatgpt.com/docs/build-skills and https://developers.openai.com/api/reference/cli | Cloud agent cannot see local files automatically; universal plugin directory has separate distribution requirements |
| Gemini CLI | `~/.gemini/skills` | https://geminicli.com/docs/cli/skills/ and https://geminicli.com/docs/cli/tutorials/skills-getting-started/ | CLI supports skill discovery/install and extensions; COS deliberately owns the source |

All adapter placements are tested locally, not actual discovery/execution. These are five commercial launch candidates, not a popularity ranking. Verify installed host docs and version before activation; if custom roots not supported by installer, stop and request reviewed adapter addition. Do not overwrite host config or permission policy. Do not install duplicate native packages alongside these stubs. Other hosts that discover `~/.agents/skills` may show the same stubs; OS-user storage remains shared, not separately secured by host identity. Earlier R1 native/MCP documentation is preserved under `reference/` for background, not current execution instructions.

Agent Skills: https://agentskills.io/specification — portable instructions/resources format.
TUF: https://theupdateframework.github.io/specification/latest/ — signed roles and anti-rollback/freeze; https://theupdateframework.io/docs/getting-started/ — implementation list including python-tuf. Prefer upstream libraries over building a remote signing protocol from scratch. Local offline manifest path is a limited release candidate, not a TUF implementation.
