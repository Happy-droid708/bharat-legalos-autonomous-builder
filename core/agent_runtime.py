from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Set

class AgentPermissionError(PermissionError): pass
class AgentDependencyError(ValueError): pass

@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    role: str
    permissions: Set[str]=field(default_factory=set)
    max_concurrency: int=1

@dataclass
class AgentTask:
    task_id: str
    agent_id: str
    payload: Dict[str,Any]
    deps: List[str]=field(default_factory=list)
    required_permissions: Set[str]=field(default_factory=set)
    status: str="PENDING"
    result: Optional[Dict[str,Any]]=None
    error: Optional[str]=None

class MultiAgentRuntime:
    """Bounded dependency-DAG scheduler; host executors must provide real isolation."""
    def __init__(self,agents: Iterable[AgentSpec],executors: Dict[str,Callable[[Dict[str,Any]],Dict[str,Any]]],max_workers:int=4):
        self.agents={a.agent_id:a for a in agents}; self.executors=executors; self.max_workers=max(1,max_workers)
        if any(a.max_concurrency < 1 for a in self.agents.values()):
            raise ValueError("Agent max_concurrency must be at least 1")
        unknown=set(executors)-set(self.agents)
        if unknown: raise ValueError(f"Executors for unknown agents: {sorted(unknown)}")
    def _validate(self,tasks):
        ids=[t.task_id for t in tasks]
        if len(ids)!=len(set(ids)): raise AgentDependencyError("Agent task ids must be unique")
        known=set(ids)
        for t in tasks:
            if t.agent_id not in self.agents or t.agent_id not in self.executors: raise AgentDependencyError(f"No executor for {t.agent_id}")
            if set(t.deps)-known: raise AgentDependencyError(f"Unknown dependencies for {t.task_id}")
            spec=self.agents[t.agent_id]
            if not t.required_permissions.issubset(spec.permissions):
                raise AgentPermissionError(f"Agent {spec.agent_id} lacks {sorted(t.required_permissions-spec.permissions)}")
    def run(self,tasks: List[AgentTask]):
        self._validate(tasks); by_id={t.task_id:t for t in tasks}; completed=set(); failures=[]; running={}
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            while len(completed)+len(failures)<len(tasks):
                progress=False
                for t in tasks:
                    if t.status!="PENDING" or len(running)>=self.max_workers: continue
                    if any(by_id[d].status in ("FAILED","BLOCKED") for d in t.deps):
                        t.status="BLOCKED"; t.error="Dependency failed"; failures.append(t.task_id); progress=True; continue
                    if not set(t.deps).issubset(completed): continue
                    spec=self.agents[t.agent_id]
                    if sum(1 for x in running.values() if x.agent_id==t.agent_id)>=spec.max_concurrency: continue
                    t.status="RUNNING"; future=pool.submit(self.executors[t.agent_id],dict(t.payload)); running[future]=t; progress=True
                if not running:
                    if not progress: raise AgentDependencyError("Dependency cycle or unschedulable graph")
                    continue
                future=next(as_completed(list(running)))
                t=running.pop(future)
                try:
                    output=future.result()
                    if not isinstance(output,dict): raise TypeError("Agent executor must return dict")
                    t.result=output; t.status="COMPLETED"; completed.add(t.task_id)
                except Exception as exc:
                    t.status="FAILED"; t.error=f"{type(exc).__name__}: {exc}"; failures.append(t.task_id)
        return {"status":"COMPLETED" if not failures else "PARTIAL_FAILURE","completed":sorted(completed),
                "failed_or_blocked":sorted(failures),"tasks":[{"task_id":t.task_id,"agent_id":t.agent_id,
                "status":t.status,"result":t.result,"error":t.error} for t in tasks]}
