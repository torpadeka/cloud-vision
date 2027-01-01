import { useEffect, useState } from 'react';
import { acceptPlanDraft, dropPlanDraft, loadPlanDrafts, loadPlayerPlan, nameOfChoice, writePlanDraft } from '../data/load';
import type { PlanDraft, PlayerPlanFile, Side } from '../data/types';

type File = { step: 'loading' } | { step: 'failed' } | { step: 'ready'; plan: PlayerPlanFile };

/** The AI draft of one part and what is happening to it. */
export type Part = { draft: PlanDraft | null } & ({ step: 'idle' | 'writing' | 'choosing' } | { step: 'problem'; problem: string });

export type Ai =
  /** There is no server. */
  | { step: 'none' }
  | { step: 'loading' }
  | { step: 'failed' }
  | { step: 'ready'; on: boolean; problem: string | null; parts: Record<Side, Part> };

/** The lines made by code and the AI drafts of the chosen games. Both are tagged with the games, so a late answer for others is never shown. */
export function usePlayerPlan(team: string, games: readonly string[], canImport: boolean) {
  const name = nameOfChoice(team, games);
  const [file, setFile] = useState<{ name: string; file: File }>();
  const [found, setFound] = useState<{ name: string; ai: Ai }>();
  const [tries, setTries] = useState(0);

  useEffect(() => {
    let wanted = true;
    const show = (now: File) => wanted && setFile({ name, file: now });
    loadPlayerPlan(team, games).then((plan) => show({ step: 'ready', plan }), () => show({ step: 'failed' }));
    if (canImport) {
      const showAi = (ai: Ai) => wanted && setFound({ name, ai });
      loadPlanDrafts(name).then(
        ({ on, problem, drafts }) => showAi({ step: 'ready', on, problem, parts: { attack: { step: 'idle', draft: drafts.attack }, defense: { step: 'idle', draft: drafts.defense } } }),
        () => showAi({ step: 'failed' }),
      );
    }
    return () => {
      wanted = false;
    };
    // `name` stands for the team and the games.
  }, [name, canImport, tries]);

  const change = (side: Side, part: (old: Part) => Part) =>
    setFound((old) => (old?.name === name && old.ai.step === 'ready' ? { name, ai: { ...old.ai, parts: { ...old.ai.parts, [side]: part(old.ai.parts[side]) } } } : old));
  const done = (side: Side, draft: PlanDraft | null, problem: string | null) =>
    change(side, () => (problem ? { step: 'problem', problem, draft } : { step: 'idle', draft }));

  const write = async (side: Side, before: PlanDraft | null) => {
    change(side, () => ({ step: 'writing', draft: before }));
    const answer = await writePlanDraft(name, side);
    done(side, ('draft' in answer && answer.draft) || before, answer.problem);
  };

  const accept = async (side: Side, draft: PlanDraft) => {
    change(side, () => ({ step: 'choosing', draft }));
    const answer = await acceptPlanDraft(name, side, draft.key);
    if ('draft' in answer) return done(side, answer.draft, null);
    // The saved draft may be another one by now, so show that one.
    const saved = await loadPlanDrafts(name).then(({ drafts }) => drafts[side], () => draft);
    done(side, saved, answer.problem);
  };

  const drop = async (side: Side, draft: PlanDraft) => {
    change(side, () => ({ step: 'choosing', draft }));
    const answer = await dropPlanDraft(name, side);
    done(side, 'draft' in answer ? null : draft, 'problem' in answer ? answer.problem : null);
  };

  return {
    file: file?.name === name ? file.file : ({ step: 'loading' } as File),
    ai: !canImport ? ({ step: 'none' } as Ai) : found?.name === name ? found.ai : ({ step: 'loading' } as Ai),
    write, accept, drop,
    tryAgain: () => {
      setFile(undefined);
      setFound(undefined);
      setTries((n) => n + 1);
    },
  };
}
