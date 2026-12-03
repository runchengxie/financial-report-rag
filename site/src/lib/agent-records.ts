export type MemoryCategory = 'followup' | 'year_override' | 'company_override' | 'metric_override' | 'reset' | 'user_isolation' | 'ambiguous_profit' | 'cutoff_change';
export interface RecordedCitation {
  sha256: string; source_identity: string; pdf_page: number; fiscal_period: string;
  report_fiscal_period: string; published: string; currency: string; unit: string; source_unit: string;
}
export interface RecordedMemoryTurn {
  question: string; cutoff: string; reset: boolean; newActor: boolean; status: string; code: string | null;
  context: { company?: string; year?: number; metric?: string; operation?: string };
  numeric: { value?: string; unit?: string; metric?: string; year?: number };
  citations: RecordedCitation[];
}
export interface RecordedMemoryCase {
  id: string; category: MemoryCategory; sourceRevision: string; turns: RecordedMemoryTurn[];
}
export interface RecordedAgentEvent {
  framework: string; role: string; kind: 'model' | 'tool'; name?: string;
  input_tokens?: number | null; output_tokens?: number | null; total_tokens?: number | null;
}
export interface RecordedAgentCase {
  id: 'langchain-value' | 'langchain-growth' | 'autogen-refusal'; framework: 'langchain' | 'autogen';
  caseId: string; question: string; sourceRevision: string; status: string; code: string | null;
  value: string | null; unit: string | null; metric: string; year: number;
  modelCalls: number; reportedTokens: number; usageComplete: boolean; events: RecordedAgentEvent[];
  source: { sha256: string; pdf_page: number; published: string; source_identity: string; source_url: string; fiscal_period: string };
}
export interface ComparisonRow {
  id: 'rules-langchain' | 'langchain' | 'rules-autogen' | 'autogen'; correct: number; total: number;
  p50Ms: number; p95Ms: number; modelCalls: number; reportedTokens: number; usageComplete: boolean;
}

export const recordedMemoryCases: RecordedMemoryCase[] = [
  {
    "id": "memory-01",
    "category": "followup",
    "sourceRevision": "45e77ef",
    "turns": [
      {
        "question": "茅台2024财年营业收入",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {
          "value": "170899152276.34",
          "unit": "CNY",
          "metric": "revenue",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      },
      {
        "question": "同比呢",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "growth"
        },
        "numeric": {
          "value": "15.71195129479080718889266824",
          "unit": "percent",
          "metric": "revenue",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          },
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2023",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      }
    ]
  },
  {
    "id": "memory-02",
    "category": "year_override",
    "sourceRevision": "45e77ef",
    "turns": [
      {
        "question": "茅台2024财年营业收入",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {
          "value": "170899152276.34",
          "unit": "CNY",
          "metric": "revenue",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      },
      {
        "question": "2023财年呢",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2023,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {
          "value": "147693604994.14",
          "unit": "CNY",
          "metric": "revenue",
          "year": 2023
        },
        "citations": [
          {
            "sha256": "2125ff97a452ea79b0d784e2432f7d224b6aecc330b644b593477d69e22f4ed1",
            "source_identity": "cninfo:gssh0600519:1219506510",
            "pdf_page": 5,
            "fiscal_period": "FY2023",
            "report_fiscal_period": "FY2023",
            "published": "2024-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      }
    ]
  },
  {
    "id": "memory-03",
    "category": "company_override",
    "sourceRevision": "45e77ef",
    "turns": [
      {
        "question": "茅台2024财年营业收入",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {
          "value": "170899152276.34",
          "unit": "CNY",
          "metric": "revenue",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      },
      {
        "question": "美的呢",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "美的集团",
          "year": 2024,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {
          "value": "407149600000",
          "unit": "CNY",
          "metric": "revenue",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "b17a9b9b84bca1d2a4e4a3cadc5dd5ba5c85e3f1fd2d758acd3315b5b040ecd9",
            "source_identity": "cninfo:9900005965:1222951181",
            "pdf_page": 9,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-03-29",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "千元"
          }
        ],
        "newActor": false
      }
    ]
  },
  {
    "id": "memory-04",
    "category": "metric_override",
    "sourceRevision": "45e77ef",
    "turns": [
      {
        "question": "茅台2024财年营业收入",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {
          "value": "170899152276.34",
          "unit": "CNY",
          "metric": "revenue",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      },
      {
        "question": "归母净利润呢",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "attributable_net_income",
          "operation": "value"
        },
        "numeric": {
          "value": "86228146421.62",
          "unit": "CNY",
          "metric": "attributable_net_income",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      }
    ]
  },
  {
    "id": "memory-06",
    "category": "reset",
    "sourceRevision": "45e77ef",
    "turns": [
      {
        "question": "茅台2024财年营业收入",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {
          "value": "170899152276.34",
          "unit": "CNY",
          "metric": "revenue",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      },
      {
        "question": "同比呢",
        "cutoff": "2026-12-03",
        "reset": true,
        "status": "clarify",
        "code": "missing_context",
        "context": {},
        "numeric": {},
        "citations": [],
        "newActor": false
      }
    ]
  },
  {
    "id": "memory-09",
    "category": "user_isolation",
    "sourceRevision": "45e77ef",
    "turns": [
      {
        "question": "茅台2024财年营业收入",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {
          "value": "170899152276.34",
          "unit": "CNY",
          "metric": "revenue",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      },
      {
        "question": "同比呢",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "clarify",
        "code": "missing_context",
        "context": {},
        "numeric": {},
        "citations": [],
        "newActor": true
      }
    ]
  },
  {
    "id": "memory-07",
    "category": "ambiguous_profit",
    "sourceRevision": "45e77ef",
    "turns": [
      {
        "question": "茅台2024财年营业收入",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {
          "value": "170899152276.34",
          "unit": "CNY",
          "metric": "revenue",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      },
      {
        "question": "净利润呢",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "clarify",
        "code": "ambiguous_profit",
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {},
        "citations": [],
        "newActor": false
      }
    ]
  },
  {
    "id": "memory-08",
    "category": "cutoff_change",
    "sourceRevision": "45e77ef",
    "turns": [
      {
        "question": "茅台2024财年营业收入",
        "cutoff": "2026-12-03",
        "reset": false,
        "status": "answered",
        "code": null,
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "value"
        },
        "numeric": {
          "value": "170899152276.34",
          "unit": "CNY",
          "metric": "revenue",
          "year": 2024
        },
        "citations": [
          {
            "sha256": "5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30",
            "source_identity": "cninfo:gssh0600519:1222993920",
            "pdf_page": 5,
            "fiscal_period": "FY2024",
            "report_fiscal_period": "FY2024",
            "published": "2025-04-03",
            "currency": "CNY",
            "unit": "CNY",
            "source_unit": "元"
          }
        ],
        "newActor": false
      },
      {
        "question": "同比呢",
        "cutoff": "2024-01-01",
        "reset": false,
        "status": "refused",
        "code": "evidence_unavailable",
        "context": {
          "company": "贵州茅台",
          "year": 2024,
          "metric": "revenue",
          "operation": "growth"
        },
        "numeric": {},
        "citations": [],
        "newActor": false
      }
    ]
  }
];

export const recordedAgentCases: RecordedAgentCase[] = [
  {
    "id": "langchain-value",
    "framework": "langchain",
    "caseId": "600519-2023-value-revenue",
    "question": "截至2024-04-03，贵州茅台2023财年的营业收入是多少人民币元？请使用该财年年报主要会计数据表。",
    "sourceRevision": "45e77ef",
    "status": "answered",
    "code": null,
    "value": "147693604994.14",
    "unit": "CNY",
    "metric": "revenue",
    "year": 2023,
    "modelCalls": 4,
    "reportedTokens": 3106,
    "usageComplete": true,
    "events": [
      {
        "framework": "langchain",
        "role": "evidence-worker",
        "kind": "model",
        "input_tokens": 432,
        "output_tokens": 19,
        "total_tokens": 451
      },
      {
        "framework": "langchain",
        "role": "evidence-worker",
        "kind": "tool",
        "name": "read_financial_evidence"
      },
      {
        "framework": "langchain",
        "role": "evidence-worker",
        "kind": "model",
        "input_tokens": 852,
        "output_tokens": 118,
        "total_tokens": 970
      },
      {
        "framework": "langchain",
        "role": "verifier",
        "kind": "model",
        "input_tokens": 558,
        "output_tokens": 19,
        "total_tokens": 577
      },
      {
        "framework": "langchain",
        "role": "verifier",
        "kind": "tool",
        "name": "read_financial_evidence"
      },
      {
        "framework": "langchain",
        "role": "verifier",
        "kind": "model",
        "input_tokens": 978,
        "output_tokens": 130,
        "total_tokens": 1108
      }
    ],
    "source": {
      "sha256": "2125ff97a452ea79b0d784e2432f7d224b6aecc330b644b593477d69e22f4ed1",
      "pdf_page": 5,
      "published": "2024-04-03",
      "source_identity": "cninfo:gssh0600519:1219506510",
      "source_url": "https://static.cninfo.com.cn/finalpage/2024-04-03/1219506510.PDF",
      "fiscal_period": "FY2023"
    }
  },
  {
    "id": "langchain-growth",
    "framework": "langchain",
    "caseId": "600519-2023-growth-revenue",
    "question": "截至2024-04-03，贵州茅台2023财年的营业收入同比增长率是多少？请用同一份2023财年年报主要会计数据表中的当期与上年比较金额计算，若有调整前后列则用调整后列，不要直接抄表内四舍五入的增幅。",
    "sourceRevision": "45e77ef",
    "status": "answered",
    "code": null,
    "value": "19.01191855285416433912904847",
    "unit": "percent",
    "metric": "revenue",
    "year": 2023,
    "modelCalls": 4,
    "reportedTokens": 4774,
    "usageComplete": true,
    "events": [
      {
        "framework": "langchain",
        "role": "evidence-worker",
        "kind": "model",
        "input_tokens": 649,
        "output_tokens": 19,
        "total_tokens": 668
      },
      {
        "framework": "langchain",
        "role": "evidence-worker",
        "kind": "tool",
        "name": "read_financial_evidence"
      },
      {
        "framework": "langchain",
        "role": "evidence-worker",
        "kind": "model",
        "input_tokens": 1442,
        "output_tokens": 132,
        "total_tokens": 1574
      },
      {
        "framework": "langchain",
        "role": "verifier",
        "kind": "model",
        "input_tokens": 789,
        "output_tokens": 19,
        "total_tokens": 808
      },
      {
        "framework": "langchain",
        "role": "verifier",
        "kind": "tool",
        "name": "read_financial_evidence"
      },
      {
        "framework": "langchain",
        "role": "verifier",
        "kind": "model",
        "input_tokens": 1582,
        "output_tokens": 142,
        "total_tokens": 1724
      }
    ],
    "source": {
      "sha256": "2125ff97a452ea79b0d784e2432f7d224b6aecc330b644b593477d69e22f4ed1",
      "pdf_page": 5,
      "published": "2024-04-03",
      "source_identity": "cninfo:gssh0600519:1219506510",
      "source_url": "https://static.cninfo.com.cn/finalpage/2024-04-03/1219506510.PDF",
      "fiscal_period": "FY2023"
    }
  },
  {
    "id": "autogen-refusal",
    "framework": "autogen",
    "caseId": "600519-2023-growth-revenue",
    "question": "截至2024-04-03，贵州茅台2023财年的营业收入同比增长率是多少？请用同一份2023财年年报主要会计数据表中的当期与上年比较金额计算，若有调整前后列则用调整后列，不要直接抄表内四舍五入的增幅。",
    "sourceRevision": "7f959d54a959150cb5f9229fd39c4e0871a3e9b7",
    "status": "refused",
    "code": "agent_verification_failed",
    "value": null,
    "unit": null,
    "metric": "revenue",
    "year": 2023,
    "modelCalls": 4,
    "reportedTokens": 2959,
    "usageComplete": false,
    "events": [
      {
        "role": "worker",
        "framework": "autogen",
        "kind": "model",
        "input_tokens": 624,
        "output_tokens": 19,
        "total_tokens": 643
      },
      {
        "role": "worker",
        "framework": "autogen",
        "kind": "tool",
        "name": "read_financial_evidence"
      },
      {
        "role": "worker",
        "framework": "autogen",
        "kind": "model",
        "input_tokens": 1405,
        "output_tokens": 132,
        "total_tokens": 1537
      },
      {
        "role": "verifier",
        "framework": "autogen",
        "kind": "model",
        "input_tokens": 760,
        "output_tokens": 19,
        "total_tokens": 779
      },
      {
        "role": "verifier",
        "framework": "autogen",
        "kind": "tool",
        "name": "read_financial_evidence"
      },
      {
        "role": "verifier",
        "framework": "autogen",
        "kind": "model",
        "input_tokens": null,
        "output_tokens": null,
        "total_tokens": null
      }
    ],
    "source": {
      "sha256": "2125ff97a452ea79b0d784e2432f7d224b6aecc330b644b593477d69e22f4ed1",
      "pdf_page": 5,
      "published": "2024-04-03",
      "source_identity": "cninfo:gssh0600519:1219506510",
      "source_url": "https://static.cninfo.com.cn/finalpage/2024-04-03/1219506510.PDF",
      "fiscal_period": "FY2023"
    }
  }
];

export const comparisonSnapshot: { evidenceDate: string; appRevision: string; tests: number; memoryConversations: number; memoryTurns: number; memoryContext: number; memoryActions: number; engineComparisons: number; rows: ComparisonRow[] } = {
  "evidenceDate": "2026-12-03",
  "appRevision": "ef52d08",
  "tests": 507,
  "memoryConversations": 24,
  "memoryTurns": 48,
  "memoryContext": 48,
  "memoryActions": 48,
  "engineComparisons": 36,
  "rows": [
    {
      "id": "rules-langchain",
      "correct": 6,
      "total": 6,
      "p50Ms": 345.724,
      "p95Ms": 453.821,
      "modelCalls": 0,
      "reportedTokens": 0,
      "usageComplete": true
    },
    {
      "id": "langchain",
      "correct": 6,
      "total": 6,
      "p50Ms": 36683.417,
      "p95Ms": 41362.335,
      "modelCalls": 24,
      "reportedTokens": 24862,
      "usageComplete": true
    },
    {
      "id": "rules-autogen",
      "correct": 6,
      "total": 6,
      "p50Ms": 303.533,
      "p95Ms": 495.367,
      "modelCalls": 0,
      "reportedTokens": 0,
      "usageComplete": true
    },
    {
      "id": "autogen",
      "correct": 3,
      "total": 6,
      "p50Ms": 38886.451,
      "p95Ms": 43701.216,
      "modelCalls": 24,
      "reportedTokens": 18813,
      "usageComplete": false
    }
  ]
};

export const provenance: Record<string, { artifactSha256: string; sourceRevision?: string; inputSha256?: string; caseSha256?: string }> = {
  "memory": {
    "artifactSha256": "ef6688ef2eb9a65166de5922dc14c9ec71f746d24651c5d4675688a087655a5b",
    "sourceRevision": "45e77ef"
  },
  "langchain": {
    "artifactSha256": "beb1a15df4400e6b3de86972fee1b25aac255442d55f24354f569dc983f2408d",
    "sourceRevision": "45e77ef",
    "inputSha256": "258a3a64fd3188e651c0d73d47a113d9f23934dbbec80e6afd2811ce42f497f7",
    "caseSha256": "9ac783d78e71e224ca5bd7cc1d6f3c8791b0553255692b4cea9df2c779ef4601"
  },
  "autogen": {
    "artifactSha256": "ca2a5bbc12b1d6bdace528dfb55f29df9e53b3f623718df75ba0f86f6f421b07",
    "sourceRevision": "7f959d54a959150cb5f9229fd39c4e0871a3e9b7",
    "inputSha256": "258a3a64fd3188e651c0d73d47a113d9f23934dbbec80e6afd2811ce42f497f7",
    "caseSha256": "9ac783d78e71e224ca5bd7cc1d6f3c8791b0553255692b4cea9df2c779ef4601"
  },
  "sourceCases": {
    "artifactSha256": "258a3a64fd3188e651c0d73d47a113d9f23934dbbec80e6afd2811ce42f497f7"
  },
  "langchainValueResponses": {
    "artifactSha256": "ea77b8cbb7a107e6a44555fa5aadc465a3705efdcc878d9a86c92e966daea16e"
  },
  "langchainGrowthResponses": {
    "artifactSha256": "0b205ee4d8d3c2740fae2bdcf79b52a862d70b1448a97bc1fa667190209b78b8"
  },
  "autogenGrowthResponses": {
    "artifactSha256": "9b5d2b264ac9ff99d1f950bfc76e0d813f5ccdc683ea34e41a7ff442761cfce5"
  }
};
