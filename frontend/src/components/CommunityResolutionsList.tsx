import React from "react";
import type { CommunityCollectiveAction } from "../types/api";

/** Numbered list of collective neighbourhood resolutions with field-check tips. */
export const CommunityResolutionsList: React.FC<{ actions: CommunityCollectiveAction[] }> = ({
  actions,
}) => (
  <ol className="divide-y divide-current/25 border-t border-current/30">
    {actions.map((act) => (
      <li key={act.order} className="py-4 grid grid-cols-1 md:grid-cols-12 gap-3 items-start">
        <div className="md:col-span-3 font-mono text-xs font-bold uppercase">
          <div>RESOLUTION 0{act.order}</div>
          <div className="opacity-75 mt-0.5">{act.target_group}</div>
        </div>
        <div className="md:col-span-6">
          <h3 className="font-serif text-base font-bold">{act.title}</h3>
          <p className="mt-1 text-sm leading-relaxed">{act.description}</p>
        </div>
        <div className="md:col-span-3 text-xs font-mono border-l-2 border-current/40 pl-3">
          <div className="font-bold uppercase">Field Check:</div>
          <div className="mt-0.5">{act.verification_tip}</div>
        </div>
      </li>
    ))}
  </ol>
);
