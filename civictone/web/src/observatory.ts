export const emotions = ['anger','fear','trust','joy','sadness','disgust','surprise','anticipation'] as const
export type Emotion = typeof emotions[number]
export type Subject = {id:string;name:string;category:'person'|'event';region:string;theme:string;description:string;event_date:string|null}
export type Summary = {subject_id?:string;category?:string;prompt_template_id?:string;n:number;mean_words:number;valence:number|null;arousal:number|null;coverage:number|null;valence_sd:number|null;arousal_sd:number|null;valence_ci:[number,number]|null;arousal_ci:[number,number]|null;emotions:Record<Emotion,number|null>}
export type Contribution = {valence:number|null;arousal:number|null;emotions:string[]}
export type Observation = {observation_id:string;subject_id:string;prompt_template_id:string;prompt_text:string;response_text:string;repetition:number;model_id:string;timestamp:string;valence:number|null;arousal:number|null;word_count:number;coverage:number|null;possible_quote_confounder:boolean;contributions:Record<string,Contribution>;emotions:Record<Emotion,number>|null}
export type Study = {schema_version:2;model_id:string|null;subjects:Subject[];target:number;counts:{collected:number;subjects:number};lexicons:{vad_available:boolean;emotion_available:boolean};observations:Observation[];subject_summaries:Summary[];category_summaries:Summary[];template_summaries:Summary[];protocol:{repetitions:number;prompts:Record<string,{id:string;template:string}[]>}}
export const fmt = (n:number|null|undefined, digits=3) => n == null ? '—' : n.toFixed(digits)
