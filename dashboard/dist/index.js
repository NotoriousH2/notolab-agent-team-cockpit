(function () {
  "use strict";

  var SDK = window.__HERMES_PLUGIN_SDK__;
  var React = SDK.React;
  var hooks = SDK.hooks;
  var fetchJSON = SDK.fetchJSON;
  var buildWsUrl = SDK.buildWsUrl;

  var h = React.createElement;
  var useState = hooks.useState;
  var useEffect = hooks.useEffect;
  var useRef = hooks.useRef;
  var useMemo = hooks.useMemo;
  var useCallback = hooks.useCallback;

  var API_BASE = "/api/plugins/notolab-agent-team-cockpit";
  var MAX_VISIBLE_ROWS = 200;
  var ROW_HEIGHT = 44;
  var REPLAY_TICK_MS = 250;

  function safeText(value) {
    if (value === null || value === undefined) return "";
    return String(value);
  }

  function formatTime(value) {
    if (value === null || value === undefined || value === "") return "";
    var d = new Date(value);
    if (isNaN(d.getTime())) return safeText(value);
    return d.toLocaleTimeString("ko-KR", { hour12: false });
  }

  function useAsyncLoad(loader, deps) {
    var state = useState({ loading: true, error: null, data: null });
    var loading = state[0].loading;
    var error = state[0].error;
    var data = state[0].data;
    var setState = state[1];
    var seqRef = useRef(0);

    useEffect(function () {
      var seq = ++seqRef.current;
      setState({ loading: true, error: null, data: null });
      loader().then(function (result) {
        if (seq === seqRef.current) setState({ loading: false, error: null, data: result });
      }).catch(function (err) {
        if (seq === seqRef.current) setState({ loading: false, error: err, data: null });
      });
    }, deps);

    return { loading: loading, error: error, data: data };
  }

  function StatusBadge(props) {
    var status = safeText(props.status);
    return h("span", {
      "data-testid": "status-badge",
      "aria-label": "상태: " + status,
      className: "tk-badge tk-badge-" + status
    }, status);
  }

  function TaskCard(props) {
    var task = props.task;
    var selected = props.selected;
    return h("button", {
      type: "button",
      className: "tk-task-card" + (selected ? " task-card-selected" : ""),
      "data-testid": "task-card",
      "data-task-id": safeText(task.id),
      "aria-label": "작업: " + safeText(task.title),
      "aria-pressed": selected ? "true" : "false",
      onClick: function () { props.onSelect(task.id); }
    },
      h("div", { className: "tk-task-card-title" }, safeText(task.title)),
      h("div", { className: "tk-task-card-meta" },
        h(StatusBadge, { status: task.status }),
        h("span", { className: "tk-task-card-assignee" }, safeText(task.assignee))
      )
    );
  }

  function BoardColumns(props) {
    var board = props.board || {};
    var columns = board.columns || [];
    var taskMap = board.tasks || {};
    return h("div", { className: "tk-board-columns", role: "list", "aria-label": "보드 열" },
      columns.map(function (col) {
        var tasks = col.tasks || (col.task_ids || []).map(function (id) { return taskMap[id]; }).filter(Boolean);
        return h("section", {
          key: safeText(col.id || col.name || col.status),
          className: "tk-board-column",
          role: "listitem",
          "aria-label": "열: " + safeText(col.title || col.label_ko || col.name || col.status)
        },
          h("header", { className: "tk-board-column-header" },
            h("h3", null, safeText(col.title || col.label_ko || col.name || col.status)),
            h("span", { className: "tk-board-column-count" }, String(tasks.length))
          ),
          h("div", { className: "tk-board-column-tasks" },
            tasks.length === 0
              ? h("p", { className: "tk-empty-hint" }, "작업이 없습니다")
              : tasks.map(function (task) {
                  return h(TaskCard, {
                    key: safeText(task.id),
                    task: task,
                    selected: props.selectedTaskId === task.id,
                    onSelect: props.onSelectTask
                  });
                })
          )
        );
      })
    );
  }

  function ProfileLanes(props) {
    var board = props.board || {};
    var taskValues = Object.keys(board.tasks || {}).map(function (id) { return board.tasks[id]; });
    var lanes = board.lanes || (board.assignees || []).map(function (entry) {
      return {
        profile: entry.profile,
        tasks: taskValues.filter(function (task) { return task.assignee === entry.profile; })
      };
    });
    return h("div", { className: "tk-profile-panes", role: "list", "aria-label": "프로파일 레인" },
      lanes.length === 0
        ? h("p", { className: "tk-empty-hint" }, "프로파일 레인이 없습니다")
        : lanes.map(function (lane) {
            return h("div", {
              key: safeText(lane.profile),
              className: "tk-profile-lane",
              role: "listitem",
              "aria-label": "프로파일: " + safeText(lane.profile)
            },
              h("h4", null, safeText(lane.profile)),
              h("span", { className: "tk-lane-count" }, String((lane.tasks || []).length))
            );
          })
    );
  }

  function ConversationFeed(props) {
    var messages = props.messages;
    var containerRef = useRef(null);
    var scrollTop = useRef(0);
    var [scrollTopState, setScrollTop] = useState(0);

    var total = messages.length;
    var visibleCount = Math.min(total, MAX_VISIBLE_ROWS);
    var estimatedHeight = total * ROW_HEIGHT;
    var offsetY = Math.floor(scrollTopState / ROW_HEIGHT) * ROW_HEIGHT;

    var sliceStart = Math.max(0, Math.floor(scrollTopState / ROW_HEIGHT) - 10);
    var sliceEnd = Math.min(total, sliceStart + visibleCount + 20);
    var slice = messages.slice(sliceStart, sliceEnd);

    return h("div", {
      className: "tk-conversation-feed",
      "data-testid": "conversation-feed",
      role: "log",
      "aria-label": "대화 피드",
      "aria-live": "polite",
      ref: containerRef,
      onScroll: function (e) {
        scrollTop.current = e.target.scrollTop;
        setScrollTop(e.target.scrollTop);
      },
      style: { height: "100%", overflowY: "auto", position: "relative" }
    },
      total === 0
        ? h("p", { className: "tk-empty-hint" }, "대화가 없습니다")
        : h("div", { style: { height: estimatedHeight, position: "relative" } },
            slice.map(function (msg, i) {
              var idx = sliceStart + i;
              return h("div", {
                key: safeText(msg.id || idx),
                className: "tk-feed-row",
                "data-testid": "conversation-row",
                style: {
                  position: "absolute",
                  top: idx * ROW_HEIGHT,
                  left: 0,
                  right: 0,
                  height: ROW_HEIGHT,
                  display: "flex",
                  alignItems: "center",
                  gap: "8px",
                  padding: "0 12px",
                  borderBottom: "1px solid #2a2a2a"
                }
              },
                h("span", { className: "tk-feed-time" }, formatTime(msg.created_at || msg.ts)),
                h("span", { className: "tk-feed-author" }, safeText(msg.speaker_label_ko || msg.speaker || msg.author || msg.profile || "system")),
                h("span", { className: "tk-feed-body" }, safeText(msg.body_ko || msg.title_ko || msg.body || msg.text || msg.message))
              );
            })
          )
    );
  }

  function EvidencePanel(props) {
    var evidence = props.evidence;
    var items = evidence ? (evidence.items || []) : [];
    var acceptance = evidence ? (evidence.acceptance || { l5: false, missing: [] }) : null;
    return h("div", {
      className: "tk-evidence-panel",
      "data-testid": "evidence-panel",
      role: "region",
      "aria-label": "증거 패널"
    },
      h("h3", null, "증거 및 수락"),
      !evidence
        ? h("p", { className: "tk-empty-hint" }, "선택된 작업이 없습니다")
        : h("div", { className: "tk-evidence-content" },
            h("div", {
              className: "tk-artifact-acceptance " + (acceptance.l5 ? "tk-artifact-accepted" : "tk-artifact-pending"),
              "data-testid": "artifact-acceptance",
              "data-accepted": acceptance.l5 ? "true" : "false",
              role: "status"
            },
              acceptance.l5
                ? "Artifact acceptance: 수락됨 (L5)"
                : "Artifact acceptance: 미수락" + ((acceptance.missing || []).length ? " — 누락: " + acceptance.missing.join(", ") : "")
            ),
            items.length === 0
              ? h("p", { className: "tk-empty-hint" }, "연결된 증거 항목이 없습니다")
              : h("ul", { className: "tk-evidence-list" },
                  items.map(function (item, i) {
                    return h("li", {
                      key: safeText((item.ref && (item.ref.run_id || item.ref.comment_id)) || i),
                      className: "tk-evidence-item tk-evidence-tier-" + safeText(item.tier),
                      "data-testid": "evidence-item"
                    },
                      h("span", { className: "tk-badge" }, safeText(item.label_ko || ("L" + item.tier))),
                      h("span", { className: "tk-evidence-detail" }, safeText(item.detail_ko)),
                      h("span", { className: "tk-evidence-verified" }, item.verified ? "검증됨" : "미검증")
                    );
                  })
                )
          )
    );
  }

  function selectedChoiceFor(checkpoint, choices) {
    if (!checkpoint) return null;
    var selectedId = (choices || {})[checkpoint.id];
    return (checkpoint.choices || []).find(function (choice) { return choice.choice_id === selectedId; }) || null;
  }

  function buildLectureReport(pack, choices) {
    var lines = [
      "# " + safeText(pack.metadata.title) + " — 강의 Debrief",
      "",
      "## Scenario",
      "- ID: " + safeText(pack.metadata.id),
      "- Duration: " + safeText(pack.metadata.duration_minutes) + "분",
      "",
      "## Chapters"
    ];
    (pack.chapters || []).forEach(function (chapter) {
      lines.push("- " + safeText(chapter.id) + ": " + safeText(chapter.title) + " (" + safeText(chapter.duration_minutes) + "분)");
    });
    lines.push("", "## Choices");
    var total = 0;
    var count = 0;
    (pack.checkpoints || []).forEach(function (checkpoint) {
      var choice = selectedChoiceFor(checkpoint, choices);
      if (!choice) return;
      var score = Object.keys(choice.rubric || {}).reduce(function (sum, key) { return sum + Number(choice.rubric[key] || 0); }, 0);
      total += score; count += 1;
      lines.push("- " + safeText(checkpoint.id) + ": " + safeText(choice.text) + " — " + String(score) + "/10");
      lines.push("  - " + safeText(choice.explanation));
    });
    if (!count) lines.push("- 선택 없음");
    lines.push("", "## Evidence Expectations");
    (pack.chapters || []).forEach(function (chapter) {
      (chapter.evidence_expectations || []).forEach(function (item) { lines.push("- [" + safeText(chapter.id) + "] " + safeText(item)); });
    });
    lines.push("", "## Rubric", "- Selected checkpoints: " + String(count), "- Total: " + String(total) + "/" + String(count * 10));
    return lines.join("\n") + "\n";
  }

  function InstructorPanel(props) {
    var scenarios = props.scenarios || [];
    var pack = props.pack;
    var chapterIndex = props.chapterIndex || 0;
    var chapters = pack ? (pack.chapters || []) : [];
    var chapter = chapters[chapterIndex] || null;
    var checkpoints = pack ? (pack.checkpoints || []) : [];
    var checkpoint = chapter ? checkpoints.find(function (cp) { return (chapter.checkpoints || []).indexOf(cp.id) >= 0; }) : null;
    var selectedChoice = selectedChoiceFor(checkpoint, props.learnerChoices);
    var rubricDimensions = pack && pack.rubric ? (pack.rubric.dimensions || []) : [];
    var selectedScore = selectedChoice ? Object.keys(selectedChoice.rubric || {}).reduce(function (sum, key) { return sum + Number(selectedChoice.rubric[key] || 0); }, 0) : 0;
    var taskMap = (props.board || {}).tasks || {};
    var missing = chapter ? (chapter.task_refs || []).filter(function (ref) { return ref.kind === "live" && !taskMap[ref.ref]; }) : [];
    return h("section", { className: "tk-panel tk-instructor-panel", role: "region", "aria-label": "Instructor Mode" },
      h("div", { className: "tk-instructor-heading" },
        h("div", null, h("p", { className: "tk-eyebrow" }, "Teaching Cockpit 2.0"),
          h("h2", { "data-testid": "scenario-title" }, pack ? safeText(pack.metadata.title) : "강의 시나리오")),
        h("label", { className: "tk-scenario-select-label" }, "시나리오",
          h("select", { "data-testid": "scenario-selector", "aria-label": "강의 시나리오 선택", value: props.scenarioId || "", disabled: props.loading,
            onChange: function (e) { props.onSelectScenario(e.target.value); } },
            scenarios.map(function (s) { return h("option", { key: safeText(s.id), value: safeText(s.id) }, safeText(s.title)); })))
      ),
      props.error ? h("p", { className: "tk-error-hint", role: "alert" }, safeText(props.error.message || props.error)) : null,
      props.loading ? h("p", { className: "tk-loading-hint" }, "시나리오를 불러오는 중...") : null,
      chapter ? h("div", { className: "tk-chapter-card", "aria-live": "polite" },
        h("div", { className: "tk-chapter-progress", "data-testid": "chapter-progress" }, "Chapter " + String(chapterIndex + 1) + " / " + String(chapters.length) + " · " + safeText(chapter.duration_minutes) + "분"),
        h("h3", { "data-testid": "chapter-title" }, safeText(chapter.title)),
        h("p", { className: "tk-chapter-objective", "data-testid": "chapter-objective" }, safeText(chapter.objective)),
        h("div", { className: "tk-instructor-prompt" }, h("strong", null, "강사 진행"), h("p", null, safeText(chapter.instructor_prompt))),
        checkpoint ? h("div", { className: "tk-checkpoint", "data-testid": "chapter-question" }, h("strong", null, "Checkpoint"), h("p", null, safeText(checkpoint.prompt))) : null,
        checkpoint ? h("fieldset", { className: "tk-learner-choices", "data-testid": "learner-choice" },
          h("legend", null, "학습자 개입 리허설 — 브라우저에만 저장"),
          (checkpoint.choices || []).map(function (choice) {
            return h("label", { className: "tk-choice-row", key: safeText(choice.choice_id) },
              h("input", { type: "radio", name: safeText(checkpoint.id), value: safeText(choice.choice_id), checked: !!selectedChoice && selectedChoice.choice_id === choice.choice_id,
                onChange: function () { props.onChoose(checkpoint.id, choice.choice_id); } }),
              h("span", null, safeText(choice.text))
            );
          })
        ) : null,
        selectedChoice ? h("div", { className: "tk-rubric-feedback", "data-testid": "rubric-feedback", role: "status" },
          h("strong", null, "Rubric " + String(selectedScore) + "/10"),
          h("p", null, safeText(selectedChoice.explanation)),
          h("ul", null, rubricDimensions.map(function (dimension) {
            return h("li", { key: safeText(dimension.id) }, safeText(dimension.label_ko) + ": " + String((selectedChoice.rubric || {})[dimension.id] || 0) + "/2");
          }))
        ) : null,
        missing.length ? h("p", { className: "tk-warning-hint", "data-testid": "lecture-warning", role: "status" }, "참조를 찾지 못했습니다: " + missing.map(function (r) { return safeText(r.ref); }).join(", ")) : null,
        h("div", { className: "tk-note-controls" },
          h("button", { type: "button", "data-testid": "instructor-note-toggle", "aria-expanded": props.noteRevealed ? "true" : "false", onClick: props.onToggleNote }, props.noteRevealed ? "강사 노트 숨기기" : "강사 노트 공개"),
          props.noteRevealed ? h("p", { className: "tk-instructor-note", "data-testid": "instructor-note", role: "status" }, safeText(chapter.instructor_note)) : null),
        h("div", { className: "tk-chapter-nav" },
          h("button", { type: "button", "data-testid": "chapter-prev", disabled: chapterIndex <= 0, onClick: props.onPrev }, "이전"),
          h("button", { type: "button", "data-testid": "lecture-report-export", onClick: props.onExport }, "Markdown 리포트 내보내기"),
          h("button", { type: "button", "data-testid": "chapter-next", disabled: chapterIndex >= chapters.length - 1, onClick: props.onNext }, "다음"))
      ) : (!props.loading ? h("p", { className: "tk-empty-hint" }, "시나리오를 선택하세요") : null)
    );
  }

  function ReplayControls(props) {
    var fixtures = props.fixtures || [];
    var selectedId = props.selectedId;
    var playing = props.playing;
    var speed = props.speed;
    var position = props.position;
    var duration = props.duration;

    return h("div", { className: "tk-replay-controls", role: "group", "aria-label": "리플레이 컨트롤" },
      h("label", { className: "tk-replay-select-label" },
        "픽스처",
        h("select", {
          "aria-label": "리플레이 픽스처 선택",
          value: selectedId || "",
          onChange: function (e) { props.onSelectFixture(e.target.value); }
        },
          h("option", { value: "" }, "선택하세요"),
          fixtures.map(function (fx) {
            return h("option", { key: safeText(fx.id), value: safeText(fx.id) },
              safeText(fx.title || fx.id));
          })
        )
      ),
      h("button", {
        type: "button",
        "data-testid": "replay-play-pause",
        "aria-label": playing ? "일시정지" : "재생",
        disabled: !selectedId,
        onClick: function () { props.onTogglePlay(); }
      }, playing ? "일시정지" : "재생"),
      h("div", { className: "tk-replay-speeds", role: "group", "aria-label": "재생 속도" },
        [1, 2, 4].map(function (s) {
          return h("button", {
            key: s,
            type: "button",
            "aria-label": "속도 " + s + "배",
            "aria-pressed": speed === s ? "true" : "false",
            disabled: !selectedId,
            onClick: function () { props.onSetSpeed(s); }
          }, s + "x");
        })
      ),
      h("div", { className: "tk-replay-seek" },
        h("input", {
          type: "range",
          min: 0,
          max: Math.max(1, duration),
          step: 1,
          value: position,
          "aria-label": "리플레이 위치",
          disabled: !selectedId,
          onChange: function (e) { props.onSeek(parseInt(e.target.value, 10)); }
        }),
        h("span", { className: "tk-replay-position" },
          String(position) + " / " + String(duration)
        )
      )
    );
  }

  function CockpitPage() {
    var [mode, setMode] = useState(function () {
      try {
        var savedMode = window.sessionStorage.getItem("notolab-cockpit-mode");
        return savedMode === "replay" || savedMode === "instructor" ? savedMode : "live";
      } catch (e) {
        return "live";
      }
    });
    var [boards, setBoards] = useState([]);
    var [boardsLoading, setBoardsLoading] = useState(true);
    var [boardsError, setBoardsError] = useState(null);
    var [boardId, setBoardId] = useState("");
    var [board, setBoard] = useState(null);
    var [boardLoading, setBoardLoading] = useState(false);
    var [boardError, setBoardError] = useState(null);
    var [selectedTaskId, setSelectedTaskId] = useState(null);
    var [taskDetail, setTaskDetail] = useState(null);
    var [taskDetailLoading, setTaskDetailLoading] = useState(false);
    var [taskDetailError, setTaskDetailError] = useState(null);
    var [evidence, setEvidence] = useState(null);
    var [fixtures, setFixtures] = useState([]);
    var [fixturesLoading, setFixturesLoading] = useState(true);
    var [fixturesError, setFixturesError] = useState(null);
    var [replayId, setReplayId] = useState("");
    var [replayData, setReplayData] = useState(null);
    var [replayLoading, setReplayLoading] = useState(false);
    var [replayError, setReplayError] = useState(null);
    var [playing, setPlaying] = useState(false);
    var [speed, setSpeed] = useState(1);
    var [position, setPosition] = useState(0);
    var [scenarios, setScenarios] = useState([]);
    var [scenarioId, setScenarioId] = useState("");
    var [scenarioPack, setScenarioPack] = useState(null);
    var [scenarioLoading, setScenarioLoading] = useState(false);
    var [scenarioError, setScenarioError] = useState(null);
    var [chapterIndex, setChapterIndex] = useState(0);
    var [noteRevealed, setNoteRevealed] = useState(false);
    var [learnerChoices, setLearnerChoices] = useState(function () {
      try { return JSON.parse(window.sessionStorage.getItem("notolab-lecture-choices") || "{}"); }
      catch (e) { return {}; }
    });
    var wsRef = useRef(null);
    var replayTimerRef = useRef(null);

    function selectMode(nextMode) {
      try { window.sessionStorage.setItem("notolab-cockpit-mode", nextMode); } catch (e) {}
      setMode(nextMode);
    }

    useEffect(function () {
      var cancelled = false;
      fetchJSON(API_BASE + "/scenarios").then(function (res) {
        if (cancelled) return;
        var list = res.scenarios || [];
        setScenarios(list);
        if (list.length) setScenarioId(function (id) { return id || list[0].id; });
      }).catch(function (err) { if (!cancelled) setScenarioError(err); });
      return function () { cancelled = true; };
    }, []);

    useEffect(function () {
      if (!scenarioId) return;
      var cancelled = false;
      setScenarioLoading(true); setScenarioError(null); setChapterIndex(0); setNoteRevealed(false);
      fetchJSON(API_BASE + "/scenarios/" + encodeURIComponent(scenarioId)).then(function (res) {
        if (cancelled) return;
        setScenarioPack(res.pack || null); setScenarioLoading(false);
      }).catch(function (err) {
        if (cancelled) return;
        setScenarioError(err); setScenarioLoading(false);
      });
      return function () { cancelled = true; };
    }, [scenarioId]);

    // Load boards
    useEffect(function () {
      var cancelled = false;
      setBoardsLoading(true);
      setBoardsError(null);
      fetchJSON(API_BASE + "/boards").then(function (res) {
        if (cancelled) return;
        var list = Array.isArray(res) ? res : (res.boards || []);
        setBoards(list);
        if (list.length > 0 && !boardId) {
          var active = Array.isArray(res) ? null : res.active;
          var selected = list.find(function (b) { return b.active || b.slug === active || b.id === active; });
          selected = selected || list[0];
          setBoardId(selected.id || selected.slug || "");
        }
        setBoardsLoading(false);
      }).catch(function (err) {
        if (cancelled) return;
        setBoardsError(err);
        setBoardsLoading(false);
      });
      return function () { cancelled = true; };
    }, []);

    // Load board
    useEffect(function () {
      if (!boardId) return;
      var cancelled = false;
      setBoardLoading(true);
      setBoardError(null);
      fetchJSON(API_BASE + "/board?board=" + encodeURIComponent(boardId)).then(function (res) {
        if (cancelled) return;
        setBoard(res);
        setBoardLoading(false);
      }).catch(function (err) {
        if (cancelled) return;
        setBoardError(err);
        setBoardLoading(false);
      });
      return function () { cancelled = true; };
    }, [boardId]);

    // Load task detail + evidence
    useEffect(function () {
      if (!selectedTaskId || !boardId) {
        setTaskDetail(null);
        setEvidence(null);
        return;
      }
      var cancelled = false;
      setTaskDetailLoading(true);
      setTaskDetailError(null);
      var taskPath = API_BASE + "/tasks/" + encodeURIComponent(selectedTaskId);
      var boardQuery = "?board=" + encodeURIComponent(boardId);
      Promise.all([
        fetchJSON(taskPath + boardQuery),
        fetchJSON(taskPath + "/conversation" + boardQuery + "&limit=200"),
        fetchJSON(API_BASE + "/evidence/" + encodeURIComponent(selectedTaskId) + boardQuery)
      ]).then(function (responses) {
        if (cancelled) return;
        var detail = responses[0] || {};
        var task = detail.task || detail;
        var conversation = responses[1] || {};
        setTaskDetail(Object.assign({}, task, { conversation: conversation.events || [] }));
        setEvidence(responses[2]);
        setTaskDetailLoading(false);
      }).catch(function (err) {
        if (cancelled) return;
        setTaskDetailError(err);
        setTaskDetailLoading(false);
      });
      return function () { cancelled = true; };
    }, [selectedTaskId, boardId]);

    // Load replay fixtures
    useEffect(function () {
      if (mode !== "replay") return;
      var cancelled = false;
      setFixturesLoading(true);
      setFixturesError(null);
      fetchJSON(API_BASE + "/replay/fixtures").then(function (res) {
        if (cancelled) return;
        var list = Array.isArray(res) ? res : (res.fixtures || []);
        setFixtures(list);
        setFixturesLoading(false);
      }).catch(function (err) {
        if (cancelled) return;
        setFixturesError(err);
        setFixturesLoading(false);
      });
      return function () { cancelled = true; };
    }, [mode]);

    // Load replay data
    useEffect(function () {
      if (!replayId) {
        setReplayData(null);
        setPosition(0);
        return;
      }
      var cancelled = false;
      setReplayLoading(true);
      setReplayError(null);
      fetchJSON(API_BASE + "/replay/" + encodeURIComponent(replayId)).then(function (res) {
        if (cancelled) return;
        setReplayData(res);
        setPosition(0);
        setReplayLoading(false);
      }).catch(function (err) {
        if (cancelled) return;
        setReplayError(err);
        setReplayLoading(false);
      });
      return function () { cancelled = true; };
    }, [replayId]);

    // Replay playback timer
    useEffect(function () {
      if (!playing || !replayData) return;
      var frames = replayData.frames || replayData.events || [];
      var duration = frames.length;
      var timer = setInterval(function () {
        setPosition(function (p) {
          if (p >= duration) {
            setPlaying(false);
            return p;
          }
          return p + 1;
        });
      }, REPLAY_TICK_MS / speed);
      replayTimerRef.current = timer;
      return function () {
        clearInterval(timer);
        replayTimerRef.current = null;
      };
    }, [playing, speed, replayData]);

    // Live WebSocket
    useEffect(function () {
      if (mode !== "live" || !boardId || !board || board.board !== boardId) return;
      var cancelled = false;
      var ws = null;
      buildWsUrl(API_BASE + "/events", { board: boardId, since: String(board.event_cursor || 0) }).then(function (url) {
        if (cancelled) return;
        ws = new WebSocket(url);
        wsRef.current = ws;
        ws.onmessage = function (ev) {
          try {
            var msg = JSON.parse(ev.data);
            if ((Array.isArray(msg.events) && msg.events.length > 0) || msg.type === "board_update" || msg.type === "task_update" || msg.type === "event") {
              fetchJSON(API_BASE + "/board?board=" + encodeURIComponent(boardId)).then(function (res) {
                setBoard(res);
              }).catch(function () {});
              if (selectedTaskId) {
                var taskPath = API_BASE + "/tasks/" + encodeURIComponent(selectedTaskId);
                var boardQuery = "?board=" + encodeURIComponent(boardId);
                fetchJSON(taskPath + "/conversation" + boardQuery + "&limit=200").then(function (res) {
                  setTaskDetail(function (detail) {
                    return detail ? Object.assign({}, detail, { conversation: res.events || [] }) : detail;
                  });
                }).catch(function () {});
              }
            }
          } catch (e) {}
        };
        ws.onerror = function () {};
        ws.onclose = function () {};
      }).catch(function () {});
      return function () {
        cancelled = true;
        if (ws) ws.close();
        wsRef.current = null;
      };
    }, [mode, boardId, board ? board.event_cursor : null, selectedTaskId]);

    var boardColumns = board ? (board.columns || []) : [];
    var boardLanes = board ? (board.lanes || []) : [];
    var conversationMessages = taskDetail ? (taskDetail.conversation || taskDetail.messages || []) : [];
    var replayFrames = replayData ? (replayData.frames || replayData.expected_conversation || replayData.events || []) : [];
    var replayDuration = replayFrames.length;
    var currentFrame = replayFrames[position] || null;

    return h("div", {
      className: "tk-cockpit-root",
      "data-testid": "cockpit-root",
      "data-mode": mode,
      role: "main",
      "aria-label": "NotoLAB 에이전팀 콕핏"
    },
      h("header", { className: "tk-cockpit-header" },
        h("h1", null, "NotoLAB 에이전팀 콕핏"),
        h("div", { className: "tk-cockpit-controls" },
          h("label", { className: "tk-board-select-label" },
            "보드",
            h("select", {
              "aria-label": "보드 선택",
              value: boardId,
              disabled: boardsLoading,
              onChange: function (e) { setBoardId(e.target.value); setSelectedTaskId(null); }
            },
              boardsLoading
                ? h("option", { value: "" }, "불러오는 중...")
                : boards.map(function (b) {
                    return h("option", { key: safeText(b.id || b.slug), value: safeText(b.id || b.slug) },
                      safeText(b.title || b.name || b.id || b.slug));
                  })
            )
          ),
          h("button", {
            type: "button",
            "data-testid": "mode-live",
            "aria-label": "라이브 모드",
            "aria-pressed": mode === "live" ? "true" : "false",
            className: "tk-mode-btn" + (mode === "live" ? " mode-btn-active" : ""),
            onClick: function () { selectMode("live"); }
          }, "라이브"),
          h("button", {
            type: "button",
            "data-testid": "mode-replay",
            "aria-label": "리플레이 모드",
            "aria-pressed": mode === "replay" ? "true" : "false",
            className: "tk-mode-btn" + (mode === "replay" ? " mode-btn-active" : ""),
            onClick: function () { selectMode("replay"); }
          }, "리플레이"),
          h("button", {
            type: "button",
            "data-testid": "instructor-mode-toggle",
            "aria-label": "Instructor Mode",
            "aria-pressed": mode === "instructor" ? "true" : "false",
            className: "tk-mode-btn" + (mode === "instructor" ? " mode-btn-active" : ""),
            onClick: function () { selectMode("instructor"); }
          }, "강의 모드")
        )
      ),
      boardsError
        ? h("div", { className: "tk-error-banner", role: "alert" }, "보드 목록을 불러오지 못했습니다: " + safeText(boardsError.message || boardsError))
        : null,
      mode === "instructor"
        ? h(InstructorPanel, {
            scenarios: scenarios, scenarioId: scenarioId, pack: scenarioPack,
            loading: scenarioLoading, error: scenarioError, board: board,
            chapterIndex: chapterIndex, noteRevealed: noteRevealed, learnerChoices: learnerChoices,
            onSelectScenario: setScenarioId,
            onChoose: function (checkpointId, choiceId) {
              setLearnerChoices(function (current) {
                var next = Object.assign({}, current); next[checkpointId] = choiceId;
                try { window.sessionStorage.setItem("notolab-lecture-choices", JSON.stringify(next)); } catch (e) {}
                return next;
              });
            },
            onExport: function () {
              if (!scenarioPack) return;
              var report = buildLectureReport(scenarioPack, learnerChoices);
              var blob = new Blob([report], { type: "text/markdown;charset=utf-8" });
              var url = URL.createObjectURL(blob);
              var link = document.createElement("a");
              link.href = url; link.download = safeText(scenarioPack.metadata.id) + "-debrief.md";
              document.body.appendChild(link); link.click(); link.remove();
              setTimeout(function () { URL.revokeObjectURL(url); }, 0);
            },
            onToggleNote: function () { setNoteRevealed(function (v) { return !v; }); },
            onPrev: function () { setChapterIndex(function (i) { return Math.max(0, i - 1); }); setNoteRevealed(false); },
            onNext: function () { setChapterIndex(function (i) { return Math.min((scenarioPack && scenarioPack.chapters ? scenarioPack.chapters.length : 1) - 1, i + 1); }); setNoteRevealed(false); }
          })
        : mode === "live"
        ? h("div", { className: "tk-cockpit-panels" },
            h("section", { className: "tk-panel tk-panel-lanes", role: "region", "aria-label": "프로파일 레인" },
              h("h2", null, "프로파일 레인"),
              boardLoading
                ? h("p", { className: "tk-loading-hint" }, "불러오는 중...")
                : boardError
                  ? h("p", { className: "tk-error-hint" }, "보드를 불러오지 못했습니다: " + safeText(boardError.message || boardError))
                  : h(ProfileLanes, { board: board })
            ),
            h("section", { className: "tk-panel tk-panel-columns", role: "region", "aria-label": "작업 열" },
              h("h2", null, "작업 열"),
              boardLoading
                ? h("p", { className: "tk-loading-hint" }, "불러오는 중...")
                : boardError
                  ? h("p", { className: "tk-error-hint" }, "보드를 불러오지 못했습니다: " + safeText(boardError.message || boardError))
                  : h(BoardColumns, {
                      board: board,
                      selectedTaskId: selectedTaskId,
                      onSelectTask: function (id) { setSelectedTaskId(id); }
                    })
            ),
            h("section", { className: "tk-panel tk-panel-detail", role: "region", "aria-label": "작업 상세" },
              h("h2", null, "작업 상세"),
              !selectedTaskId
                ? h("p", { className: "tk-empty-hint" }, "작업을 선택하세요")
                : taskDetailError
                  ? h("p", { className: "tk-error-hint" }, "작업을 불러오지 못했습니다: " + safeText(taskDetailError.message || taskDetailError))
                  : taskDetailLoading || !taskDetail
                    ? h("p", { className: "tk-loading-hint" }, "불러오는 중...")
                    : h("div", null,
                        h("h3", null, safeText(taskDetail.title)),
                        h("div", { className: "tk-task-detail-meta" },
                          h(StatusBadge, { status: taskDetail.status }),
                          h("span", null, safeText(taskDetail.assignee))
                        ),
                        h("div", { className: "tk-conversation-feed-wrap" },
                          h(ConversationFeed, { messages: conversationMessages })
                        ),
                        h(EvidencePanel, { evidence: evidence })
                      )
            )
          )
        : h("div", { className: "tk-cockpit-replay" },
            h("section", { className: "tk-panel tk-panel-replay-controls", role: "region", "aria-label": "리플레이 컨트롤" },
              h("h2", null, "리플레이"),
              fixturesLoading
                ? h("p", { className: "tk-loading-hint" }, "픽스처를 불러오는 중...")
                : fixturesError
                  ? h("p", { className: "tk-error-hint" }, "픽스처를 불러오지 못했습니다: " + safeText(fixturesError.message || fixturesError))
                  : h(ReplayControls, {
                      fixtures: fixtures,
                      selectedId: replayId,
                      playing: playing,
                      speed: speed,
                      position: position,
                      duration: replayDuration,
                      onSelectFixture: function (id) {
                        setReplayId(id);
                        setPlaying(false);
                        setPosition(0);
                      },
                      onTogglePlay: function () { setPlaying(function (p) { return !p; }); },
                      onSetSpeed: function (s) { setSpeed(s); },
                      onSeek: function (p) { setPosition(p); }
                    })
            ),
            h("section", { className: "tk-panel tk-panel-replay-view", role: "region", "aria-label": "리플레이 뷰" },
              h("h2", null, "리플레이 뷰"),
              !replayId
                ? h("p", { className: "tk-empty-hint" }, "픽스처를 선택하세요")
                : replayLoading
                  ? h("p", { className: "tk-loading-hint" }, "불러오는 중...")
                  : replayError
                    ? h("p", { className: "tk-error-hint" }, "리플레이를 불러오지 못했습니다: " + safeText(replayError.message || replayError))
                    : h("div", { className: "tk-replay-frame-view" },
                        currentFrame
                          ? h("div", { className: "tk-replay-frame" },
                              h("div", { className: "tk-replay-frame-time" }, formatTime(currentFrame.ts || currentFrame.created_at)),
                              h("div", { className: "tk-replay-frame-body" }, safeText(currentFrame.body_ko || currentFrame.title_ko || currentFrame.body || currentFrame.text || currentFrame.message || JSON.stringify(currentFrame)))
                            )
                          : h("p", { className: "tk-empty-hint" }, "프레임이 없습니다")
                      )
            )
          )
    );
  }

  window.__HERMES_PLUGINS__.register("notolab-agent-team-cockpit", CockpitPage);
})();
