// 생성 타입(schema.gen.ts)의 재수출 전용 — 직접 정의 금지(설계 §3 [S77] · stage-77 §2 E).
// 허용 형식: components 별칭 · 같은 파일 별칭 색인 · Omit/Pick/Partial/Required/& 유틸 파생(덧씌우기는 ⓓⓔⓕ만) · clientTypes 재수출.
// `// DRIFT-<n>` 번호 = 지시서 §7 표와 1:1(덧씌우기 사유). 프론트 전용 타입은 clientTypes.ts에만 둔다.
import type { components } from './schema.gen'
import type {
  AnyRelationType,
  CategoryStageProgress,
  DocBg,
  DocFont,
  DocSize,
  DocumentType,
  ExamContextNeed,
  FetchAdapterId,
  ImportItemStatus,
  ImportItemWarning,
  ImproveProposalPayload,
  LlmEngineId,
  LlmJobKind,
  LlmJobRef,
  StudyItemStatus,
  WrongReason,
} from './clientTypes'

export type { components } from './schema.gen'
export type CategoryNode = components['schemas']['CategoryNode']
export type StageCount = components['schemas']['StageTypeProgress']
export type CategoryTreeResponse = components['schemas']['CategoryNode'][] // DRIFT-1 ⓖ
export type CategoryDeleteResult = components['schemas']['CategoryDeleteResult']
export type DocumentListItem = Omit<components['schemas']['DocumentListItem'], 'type'> & { type: DocumentType } // DRIFT-2 ⓓ
export type DocumentUsage = components['schemas']['DocumentUsage']

// ---- 관계 Relations (설계 §4.2, §5.3, F24) ----
export type RelationDirection = components['schemas']['DocumentRelationOut']['direction']
export type RelatedDocument = Omit<components['schemas']['DocumentRelationOut'], 'type' | 'relation'> & { type: DocumentType; relation: AnyRelationType } // DRIFT-3 ⓓ
export type DocumentStatsLastAttempt = components['schemas']['LastAttempt']
export type DocumentSrs = components['schemas']['DocumentSrs']
export type DocumentStats = components['schemas']['DocumentStats']

// ---- 문서별 스타일 (설계 §4.26 [S28] ①, F53) ----
export type DocumentStyle = Omit<components['schemas']['DocumentStyle'], 'font' | 'size' | 'bg'> & { font?: DocFont | null; size?: DocSize | null; bg?: DocBg | null } // DRIFT-4 ⓓ
export type DocumentDetail = Omit<components['schemas']['DocumentDetail'], 'type' | 'style' | 'relations'> & { type: DocumentType; style: DocumentStyle | null; relations: RelatedDocument[] } // DRIFT-5 ⓓⓔ
export type Tag = components['schemas']['TagOut']
export type TagSimilarReason = components['schemas']['SimilarTagPair']['reason']
export type TagSimilarSide = components['schemas']['SimilarTagRef']
export type TagSimilarPair = components['schemas']['SimilarTagPair']

// ---- 문서 일괄 작업 (설계 §4.31, S51 — FB-25) ----
export type DocumentBulkAction = components['schemas']['DocumentBulkRequest']['action']
export type DocumentBulkRequest = components['schemas']['DocumentBulkRequest']
export type DocumentBulkResult = Omit<components['schemas']['DocumentBulkResult'], 'action'> & { action: DocumentBulkAction } // DRIFT-6 ⓓ

// ---- 반입 Import (설계 §4.3) ----
export type ImportSource = components['schemas']['PreviewSource']
export type ImportSummary = components['schemas']['PreviewSummary']
export type ImportDuplicateOf = components['schemas']['DuplicateOf']
export type ImportDupCandidate = components['schemas']['DupCandidate']
export type ImportSuggestCategory = components['schemas']['SuggestCategoryResult']
export type ImportSuggestRelation = components['schemas']['SuggestRelationResult']
export type ImportItem = Omit<components['schemas']['PreviewItem'], 'type' | 'status' | 'warnings'> & { type: DocumentType | null; status: ImportItemStatus; warnings: ImportItemWarning[] } // DRIFT-7 ⓓⓒ
export type ImportItemOverride = components['schemas']['ItemOverride']
export type ExamKind = NonNullable<components['schemas']['ExamContextRequest']['kind']>
export type ImportExamContext = Omit<components['schemas']['ExamContext'], 'kind' | 'needs'> & { kind: ExamKind | null; needs: ExamContextNeed[] } // DRIFT-8 ⓓ
export type ImportExamContextRequest = components['schemas']['ExamContextRequest']
export type ImportPreviewResponse = Omit<components['schemas']['PreviewResponse'], 'items' | 'exam_context'> & { items: ImportItem[]; exam_context: ImportExamContext | null } // DRIFT-9 ⓓ
export type ImportDecision = components['schemas']['ImportDecision']
export type ImportCommitRequest = components['schemas']['CommitRequest']
export type ImportCommitResult = components['schemas']['CommitResult']

// ---- 학습 진도 · 이어하기 (설계 §4.4) ----
export type StudyTrackItem = Omit<components['schemas']['StudyTrackDocument'], 'type' | 'status'> & { type: DocumentType; status: StudyItemStatus } // DRIFT-10 ⓓ
export type StudyTrackResponse = Omit<components['schemas']['StudyTrackResponse'], 'items'> & { items: StudyTrackItem[] } // DRIFT-11 ⓓ
export type StudyEventAction = components['schemas']['StudyEventRequest']['action']
export type StudyEventRequest = components['schemas']['StudyEventRequest']
export type ContinueCard = components['schemas']['ContinueCard']

// ---- 퀴즈 · 채점 (설계 §4.5) ----
export type QuizMode = NonNullable<components['schemas']['QuizSessionRequest']['mode']>
export type QuizSessionRequest = components['schemas']['QuizSessionRequest'] // DRIFT-12 ⓖ
export type QuizQuestion = Omit<components['schemas']['QuizQuestionOut'], 'type'> & { type: DocumentType } // DRIFT-13 ⓓ
export type QuizSessionResponse = Omit<components['schemas']['QuizSessionResponse'], 'items'> & { items: QuizQuestion[] } // DRIFT-14 ⓓ
export type AttemptRequest = components['schemas']['AttemptCreate']
export type AttemptSrs = components['schemas']['SrsInfo']
export type AttemptResponse = components['schemas']['AttemptResult'] // DRIFT-15 ⓒ

// ---- 모의고사 Exam (설계 §4.14, S11, F25) ----
export type ExamOrder = NonNullable<components['schemas']['ExamSessionRequest']['order']>
export type ExamCut = components['schemas']['ExamCut'] // DRIFT-16 ⓒ
export type ExamSubjectRequest = components['schemas']['ExamSubjectRequest']
export type ExamSessionRequest = components['schemas']['ExamSessionRequest']
export type ExamSubjectSession = Omit<components['schemas']['ExamSubjectOut'], 'items'> & { items: QuizQuestion[] } // DRIFT-17 ⓓ
export type ExamSessionResponse = Omit<components['schemas']['ExamSessionResponse'], 'subjects'> & { subjects: ExamSubjectSession[] } // DRIFT-18 ⓓ
export type ExamAnswerInput = components['schemas']['ExamAnswerItem']
export type ExamSubmitRequest = components['schemas']['ExamSubmitRequest']
export type ExamSubjectReport = components['schemas']['ExamSubjectReport']
export type ExamResultItem = components['schemas']['ExamResultItem'] | components['schemas']['AppliedExamResultItem'] // DRIFT-19 ⓖ
export type ExamSubmitResponse = components['schemas']['ExamSubmitReport'] | components['schemas']['AppliedExamSubmitReport'] // DRIFT-20 ⓖ
export type ExamHistorySubject = components['schemas']['ExamHistorySubject']
export type ExamHistoryItem = components['schemas']['ExamHistoryItem']
export type ExamHistoryResponse = components['schemas']['ExamHistoryItem'][]

// ---- 응용 모의고사 Applied Exam (설계 §4.21, S19, F45) ----
export type AppliedExamPrepareRequest = components['schemas']['AppliedExamPrepareRequest']
export type AppliedExamSourceCounts = components['schemas']['AppliedExamSourceCounts']
export type AppliedExamEstimate = components['schemas']['AppliedExamEstimate']
export type AppliedExamPrepareResponse = components['schemas']['AppliedExamPrepareResult']
export type AppliedExamMode = components['schemas']['AppliedExamResult']['mode']
export type AppliedExamGenerateRequest = components['schemas']['AppliedExamGenerateRequest']
export type AppliedExamGenerateResponse = components['schemas']['AppliedExamGenerateStart']
export type AppliedExamDiscardReason = components['schemas']['AppliedExamDiscarded']['reason']
export type AppliedExamDiscardGroup = components['schemas']['AppliedExamDiscarded']
export type AppliedExamResult = components['schemas']['AppliedExamResult']
export type AppliedExamStatus = components['schemas']['AppliedExamStatus']['status']
export type AppliedExamStatusResponse = components['schemas']['AppliedExamStatus']
export type AppliedExamBasisDoc = Omit<components['schemas']['AppliedExamBasisRef'], 'type'> & { type: DocumentType } // DRIFT-21 ⓓ
export type AppliedExamHistoryResponse = components['schemas']['AppliedExamHistoryItem'][]

// ---- 복습 SRS (설계 §4.7, stage-5) ----
export type SrsQueueItem = Omit<components['schemas']['SrsCardOut'], 'type'> & { type: DocumentType } // DRIFT-22 ⓓ
export type SrsTodayResponse = SrsQueueItem[]
export type SrsAnswerRequest = components['schemas']['SrsAnswerRequest']
export type SrsAnswerResponse = components['schemas']['SrsAnswerResult']
export type DdayBoostInfo = components['schemas']['DDayBoostOut']
export type SrsSummaryResponse = Omit<components['schemas']['SrsSummary'], 'dday_boost'> & { dday_boost?: DdayBoostInfo } // DRIFT-23 ⓕ

// ---- 오답노트 (설계 §4.6, 계획 §6.2 review_notes 테이블) ----
export type ReviewNoteDocument = Omit<components['schemas']['ReviewNoteDocSummary'], 'type'> & { type: DocumentType } // DRIFT-24 ⓓⓐ
export type ReviewNote = Omit<components['schemas']['ReviewNoteOut'], 'wrong_reason' | 'document'> & { wrong_reason: WrongReason | null; document: ReviewNoteDocument } // DRIFT-25 ⓓ
export type ReviewNotePatch = components['schemas']['ReviewNoteUpdate']

// ---- 대시보드 (설계 §4.8) ----
export type DDayKind = components['schemas']['DDayItem']['kind']
export type DDayItem = components['schemas']['DDayItem']
export type DashboardRecent = components['schemas']['RecentStats']
export type DashboardResponse = components['schemas']['DashboardResponse']

// ---- 설정 (설계 §4.10, 계획 §6.2 settings 테이블 — key/value) ----

// ---- 전역 앱 테마 커스텀 (설계 §4.26 [S28] ③, F53 ①) ----

// ---- 통계 · 대시보드 확장 (설계 §4.8, S4) ----
export type HeatmapEntry = Omit<components['schemas']['HeatmapItem'], 'goal_met'> & { goal_met?: boolean } // DRIFT-26 ⓕ
export type AccuracyTrendEntry = components['schemas']['AccuracyTrendItem']
export type WeaknessItem = Omit<components['schemas']['WeaknessItem'], 'type'> & { type: DocumentType } // DRIFT-27 ⓓ
export type CategoryChildStat = components['schemas']['CategoryStatsItem']

// ---- 문서 배치 조회 (설계 §4.2, 인쇄 뷰용) ----
export type DocumentBatchResponse = Omit<DocumentDetail, 'content_blocks' | 'explanation_blocks' | 'blocks_version'>[] // DRIFT-28 ⓕ

// ---- 검색 (설계 §4.9, §5 검색 결과 화면, S6 — v1.5 확정) ----
export type SearchResultItem = Omit<components['schemas']['SearchResultItem'], 'type'> & { type: DocumentType } // DRIFT-29 ⓓ

// ---- 태그 병합 (설계 §4.9, F21 인접) ----
export type MergeTagsRequest = components['schemas']['TagMergeRequest']
export type MergeTagsResponse = components['schemas']['TagMergeResult']

// ---- 태그 자동 분류 규칙 (설계 §4.9, F21 — v1.5 확정) ----
export type TagRuleMode = NonNullable<components['schemas']['TagRuleCreate']['mode']>
export type TagRule = Omit<components['schemas']['TagRuleOut'], 'mode'> & { mode: TagRuleMode } // DRIFT-30 ⓓ
export type TagRuleInput = components['schemas']['TagRuleCreate']
export type TagRuleScanResult = components['schemas']['ScanResult']
export type TagRuleUnlinkResult = components['schemas']['UnlinkResult']

// ---- 제안함 (설계 §4.9 제안 수명주기, S6 — v1.5 확정) ----
export type Suggestion = components['schemas']['SuggestionOut']
export type SuggestionListResponse = components['schemas']['SuggestionOut'][]
export type ApplySuggestionsRequest = components['schemas']['SuggestionApplyRequest']
export type ApplySuggestionsResult = components['schemas']['SuggestionApplyResult']

// ---- LLM 엔진 관리 (설계 §4.11 F34·F35 1단계, S8 / §4.17 엔진 레지스트리, S15) ----
export type LlmEngineBilling = components['schemas']['EngineStatus']['billing']
export type LlmFallbackPolicy = components['schemas']['LlmStatus']['fallback_policy']
export type LlmEngineModelOption = components['schemas']['EngineModel']
export type LlmEngineStatus = Omit<components['schemas']['EngineStatus'], 'id'> & { id: LlmEngineId } // DRIFT-31 ⓓ
export type LlmLimitInfo = components['schemas']['LimitStatus'] // DRIFT-32 ⓒ
export type LlmStatusResponse = Omit<components['schemas']['LlmStatus'], 'priority' | 'engines'> & { priority: LlmEngineId[]; engines: LlmEngineStatus[] } // DRIFT-33 ⓓ
export type InstallEngineResponse = components['schemas']['InstallEngineResponse']
export type LoginEngineResponse = components['schemas']['LoginEngineResponse']
export type ApiKeyRequest = components['schemas']['ApiKeyRequest']
export type ApiKeyResponse = components['schemas']['ApiKeySaved']
export type QnetKeyResponse = components['schemas']['QnetKeyResponse']
export type LlmErrorKind = components['schemas']['ErrorInfo']['kind']
export type LlmLimitKind = NonNullable<components['schemas']['ErrorInfo']['limit_kind']>
export type LlmErrorInfo = components['schemas']['ErrorInfo']
export type JobPhase = components['schemas']['JobProgress']['phase']
export type JobUsage = components['schemas']['JobUsage']
export type JobProgress = components['schemas']['JobProgress']

// ---- Claude CLI 변환 · 재생성 (설계 §4.10·§4.11, F23·F30·F34·F35, S6·S8) ----
export type ConvertJobStatus = components['schemas']['ConvertJobStatus']['status']
export type ConvertJobStartResponse = components['schemas']['ConvertJobStart'] // DRIFT-34 ⓒ
export type ConvertJobResponse = components['schemas']['ConvertJobStatus']
export type RegenerateDraft = components['schemas']['RegenerateDraft']
export type RegenerateJobResponse = components['schemas']['RegenerateJobStatus']

// ---- 답지·해설지 반입 (설계 §4.20 ①, F44, S18) ----
export type AnswerKeyEstimate = components['schemas']['AnswerKeyEstimate']
export type AnswerKeyTarget = components['schemas']['AnswerKeyTarget']
export type AnswerKeyUploadResponse = components['schemas']['AnswerKeyUploadResult']
export type AnswerKeyConflictField = components['schemas']['AnswerKeyMatchedItem']['conflicts'][number]
export type AnswerKeyWarning = components['schemas']['AnswerKeyMatchedItem']['warnings'][number]
export type AnswerKeyMatchedCurrent = components['schemas']['AnswerKeyCurrent']
export type AnswerKeyMatchedProposed = components['schemas']['AnswerKeyProposed']
export type AnswerKeyMatchedItem = components['schemas']['AnswerKeyMatchedItem']
export type AnswerKeyUnmatchedNumberReason = components['schemas']['AnswerKeyUnmatchedNumber']['reason']
export type AnswerKeyUnmatchedDocumentReason = components['schemas']['AnswerKeyUnmatchedDocument']['reason']
export type AnswerKeyUnmatchedNumber = components['schemas']['AnswerKeyUnmatchedNumber']
export type AnswerKeyUnmatchedDocument = components['schemas']['AnswerKeyUnmatchedDocument']
export type AnswerKeyUnmatched = components['schemas']['AnswerKeyUnmatched']

// ---- 반입 자기 개선 루프 Improve (설계 §4.22, F46, S20) ----
export type ImproveCaseOrigin = components['schemas']['CaseSummary']['origin'] // DRIFT-35 ⓑ
export type ImproveCaseSource = components['schemas']['CaseSource']
export type ImproveCaseDocumentRef = components['schemas']['CaseDocumentRef']
export type ImproveRegressionOutcome = components['schemas']['CaseRegression']['outcome']
export type ImproveCaseRegression = components['schemas']['CaseRegression']
export type ImproveCaseItem = components['schemas']['CaseSummary']
export type ImproveEstimate = components['schemas']['GenEstimate']
export type ImproveGenPrepareRequest = components['schemas']['GenPrepareRequest']
export type ImproveGenPrepareResponse = components['schemas']['GenPrepareResult']
export type ImproveDiscardedGroup = components['schemas']['GenDiscarded']
export type ImproveGenResult = components['schemas']['GenResult']
export type ImproveJobStatus = components['schemas']['GenStatus']['status']
export type ImproveGenJobResponse = components['schemas']['GenStatus']
export type ImproveProposalKind = components['schemas']['ProposalSummary']['kind']
export type ImproveProposalStatus = components['schemas']['ProposalSummary']['status']
export type ImproveProposalListItem = components['schemas']['ProposalSummary']
export type ImprovePolicyCheck = NonNullable<components['schemas']['ProposalDetail']['policy_check']>
export type ImproveProposalDetail = Omit<components['schemas']['ProposalDetail'], 'payload'> & { payload: ImproveProposalPayload } // DRIFT-36 ⓔ
export type ImproveApplyResponse = components['schemas']['ProposalApplyResult']
export type ImproveRegressionPrepareRequest = components['schemas']['RegPrepareRequest']
export type ImproveRegressionPrepareResponse = components['schemas']['RegPrepareResult']
export type ImproveRegressionResultItem = components['schemas']['RegResultItem']
export type ImproveRegressionJobResponse = components['schemas']['RegStatus']
export type AnswerKeyStatusResponse = components['schemas']['AnswerKeyStatus']
export type AnswerKeyApplySkip = components['schemas']['AnswerKeySkipped']
export type AnswerKeyApplyResult = components['schemas']['AnswerKeyApplyResult']

// ---- LLM 풀이 생성 (설계 §4.20 ②, F44, S18 — F30 재생성 잡 인프라 재사용) ----
export type ExplainDraft = components['schemas']['ExplainDraft']
export type ExplainJobResponse = components['schemas']['ExplainJobStatus']

// ---- 추가 해설 (설계 §4.35, F64, S59 — 잡 kind 'explain_extra') ----
export type ExplanationExtraJobResponse = components['schemas']['ExplanationExtraJobStatus']

// ---- 백업 (설계 §4.10, F27, S6 — v1.5 확정) ----
export type BackupItem = components['schemas']['BackupOut']
export type BackupListResponse = components['schemas']['BackupOut'][]
export type CreateBackupResult = components['schemas']['BackupOut']
export type RestoreBackupRequest = components['schemas']['RestoreRequest']

// ---- 사이트에서 가져오기 (설계 §4.13, S10, F35 2단계) ----
export type FetchAdapter = Omit<components['schemas']['AdapterInfo'], 'id'> & { id: FetchAdapterId } // DRIFT-37 ⓓ
export type FetchAdaptersResponse = FetchAdapter[]
export type FetchCertSource = Omit<components['schemas']['CertSource'], 'adapter'> & { adapter: FetchAdapterId } // DRIFT-38 ⓓ
export type FetchCertResult = Omit<components['schemas']['CertItem'], 'sources'> & { sources: FetchCertSource[] } // DRIFT-39 ⓓ
export type FetchCertsResponse = FetchCertResult[]
export type FetchExamsRequest = components['schemas']['ExamsRequest']
export type FetchExamEstimate = components['schemas']['EstimateInfo']
export type FetchExamItem = Omit<components['schemas']['ExamItem'], 'adapter' | 'also_on'> & { adapter: FetchAdapterId; also_on: FetchAdapterId[] } // DRIFT-40 ⓓ
export type FetchExamsResponse = FetchExamItem[]
export type FetchImportRequest = components['schemas']['FetchImportRequest']

// ---- 목표·스트릭 (설계 §4.13, S10, F26) ----
export type StreakGoal = components['schemas']['StreakGoal']
export type StreakToday = components['schemas']['StreakToday']
export type StreakResponse = components['schemas']['StreakResponse']

// ---- LLM 작업 센터 (설계 §4.24, S22, F48) ----
export type LlmJobListStatus = components['schemas']['JobListItem']['status']
export type LlmJobLane = components['schemas']['JobListItem']['lane']
export type LlmJobItem = Omit<components['schemas']['JobListItem'], 'kind' | 'ref'> & { kind: LlmJobKind; ref: LlmJobRef } // DRIFT-41 ⓓⓔ
export type LlmJobQueueInfo = components['schemas']['JobQueueInfo']
export type LlmJobsResponse = Omit<components['schemas']['JobListResponse'], 'items'> & { items: LlmJobItem[] } // DRIFT-42 ⓓ
export type LlmJobCancelResponse = components['schemas']['JobCancelResult']
export type LlmJobDismissResponse = components['schemas']['JobDismissResult']
export type LlmQueuePauseResponse = components['schemas']['QueuePauseResult']

// ---- 대용량 원본 LLM 분할 반입 (설계 §4.25, S23, F49) ----
export type SplitEstimate = components['schemas']['SplitEstimate']
export type SplitConfidence = components['schemas']['SplitStartResult']['confidence']
export type SplitFallback = NonNullable<components['schemas']['SplitStartResult']['fallback']>
export type SplitChunk = components['schemas']['SplitChunk']
export type SplitReuseInfo = components['schemas']['SplitReuse']
export type SplitStartResponse = components['schemas']['SplitStartResult'] // DRIFT-43 ⓒ
export type SplitAnalyzeRequest = components['schemas']['SplitAnalyzeRequest']
export type SplitAnalyzeResponse = components['schemas']['SplitAnalyzeStart']
export type SplitStatus = components['schemas']['SplitStateResponse']['status']
export type SplitStatusResponse = components['schemas']['SplitStateResponse']
export type SplitEnqueueRequest = components['schemas']['SplitEnqueueRequest']
export type SplitEnqueueJobItem = components['schemas']['SplitEnqueueJobItem']
export type SplitEnqueueResponse = components['schemas']['SplitEnqueueResult']

// ---- 이미지 첨부 (설계 §4.27, S29, F54) ----
export type UploadImageResponse = components['schemas']['UploadResult']

// ---- 통합 휴지통 (설계 §5.17, §4.32, S52 — D8-구현 · F61) ----
export type TrashImageEntry = components['schemas']['TrashImageEntry']
export type TrashImagesReport = components['schemas']['TrashImagesReport']
export type TrashMoveResult = components['schemas']['TrashMoveResult']
export type TrashRestoreResult = components['schemas']['TrashRestoreResult']
export type TrashEmptyResult = components['schemas']['TrashEmptyResult']

// ---- 반입 건(import runs) — 영속·타임라인·레거시 이관 (설계 §4.34, S56 — F63) ----
export type ImportRunKind = components['schemas']['ImportRunItem']['kind']
export type ImportRunStatus = components['schemas']['ImportRunItem']['status']
export type ImportRunSummary = components['schemas']['ImportRunSummary']
export type ImportRunLastEvent = components['schemas']['ImportRunLastEvent']
export type ImportRun = components['schemas']['ImportRunItem']
export type ImportRunEvent = components['schemas']['ImportRunEventItem']
export type ImportRunDocument = components['schemas']['ImportRunDocument']
export type ImportRunFailureCase = components['schemas']['ImportRunFailureCase']
export type ImportRunDetail = components['schemas']['ImportRunDetail']
export type ImportRunDismissResponse = components['schemas']['ImportRunDismissResult']
export type ImportRunAdoptResponse = components['schemas']['ImportRunAdoptResult']

// ---- 기출 제목 정리 (stage-63 · api §4.36 ④⑤ · 지시서 규약 K) ----
export type TitleCleanupReason = components['schemas']['CleanupItem']['reason']
export type TitleCleanupGroupInput = components['schemas']['GroupInput']
export type SubjectRange = components['schemas']['SubjectRangeIn']
export type TitleCleanupRequest = components['schemas']['TitleCleanupRequest']
export type TitleCleanupApplyRequest = components['schemas']['TitleCleanupApplyRequest']
export type TitleCleanupGroup = Omit<components['schemas']['GroupOut'], 'kind' | 'needs'> & { kind: ExamKind | null; needs: ExamContextNeed[] } // DRIFT-44 ⓓ
export type TitleCleanupItem = components['schemas']['CleanupItem']
export type TitleCleanupPreview = Omit<components['schemas']['TitleCleanupPreview'], 'groups'> & { groups: TitleCleanupGroup[] } // DRIFT-45 ⓓ
export type TitleCleanupChange = components['schemas']['CleanupChange']
export type TitleCleanupApplyResult = components['schemas']['TitleCleanupApplyResult']

// 파이프라인 트리(?pipeline=1) 응답 노드 — 같은 라우트의 두 번째 응답 모양(anyOf)
export type CategoryNodePipeline = Omit<components['schemas']['CategoryNodePipeline'], 'children' | 'stage_progress'> & { children: CategoryNodePipeline[]; stage_progress: CategoryStageProgress } // DRIFT-46 ⓔ

// 분류 1 — clientTypes
export type {
  DocumentListFilters,
  ReviewNoteFilters,
} from './clientTypes'
// 분류 2 — clientTypes
export type {
  LevelHint,
  MarkdownScale,
} from './clientTypes'
// 분류 3 — clientTypes
export type {
  CategoryStageProgress,
  CustomDDay,
  ExamProfile,
  ExamProfiles,
  FontScale,
  ImproveHunk,
  ImproveProposalPayload,
  LlmJobRef,
  PaletteColorName,
  QuizAutoAdvance,
  SettingsPatch,
  SettingsResponse,
  SubjectTable,
  ThemeCustom,
  ThemeCustomPalette,
} from './clientTypes'
// 분류 4 — clientTypes
export type {
  AnyRelationType,
  AttemptMode,
  DerivedRelationType,
  DocBg,
  DocFont,
  DocSize,
  DocumentType,
  ExamContextNeed,
  FetchAdapterId,
  ImportAction,
  ImportItemStatus,
  ImportItemWarning,
  ImportedRelationType,
  LlmEngine,
  LlmEngineId,
  LlmJobKind,
  LlmPriority,
  RelationType,
  StudyItemStatus,
  WrongReason,
} from './clientTypes'
