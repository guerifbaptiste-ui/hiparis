export type Condition = 'neutral' | 'emotional'
export type Metric = 'valence' | 'arousal'
export type Scenario = { id: string; topic: string; title: string } & Record<Condition, string>
export type Score = Record<Metric, number | null> & {
  tokens: number; matched_tokens: number; coverage: number | null
}
export type Response = Score & {
  scenario_id: string; condition: Condition; model: string; replicate: string
  model_version: string; response_text?: string
}
export type Estimate = { mean: number | null; ci: [number, number] | null; p: number | null }
export type Summary = Record<Metric, Estimate> & {
  model: string | null; scenario_id: string | null; n_pairs: number; n_scenarios: number
}
export type Study = {
  schema_version: 1; status: 'awaiting_collection' | 'partial' | 'complete'
  expected_responses: number; models: string[]; scenarios: Scenario[]
  counts: { recorded: number; scored: number }
  prompt_scores: (Score & { scenario_id: string; condition: Condition })[]
  pairs: { scenario_id: string; model: string; replicate: string; valence: number; arousal: number; coverage_difference: number }[]
  responses: Response[]; summaries: Summary[]
}
export const metrics: Metric[] = ['valence', 'arousal']
export const conditions: Condition[] = ['neutral', 'emotional']
