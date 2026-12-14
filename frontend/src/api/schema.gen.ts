// 생성물 — 수기 수정 금지 (frontend/scripts/gen-api.mjs 출력 · 타입만)
// 갱신 = python backend/scripts/dump_openapi.py → npm run gen:api (설계 §3 [S77])

export interface components {
    schemas: {
        AccuracyTrendItem: {
            accuracy: number;
            attempts: number;
            correct: number;
            date: string;
        };
        AdapterInfo: {
            available: boolean;
            id: string;
            key_registered: boolean | null;
            key_suffix: string | null;
            name: string;
            notice: string;
            priority: number;
        };
        AnswerKeyApplyRequest: {
            document_ids?: number[];
        };
        AnswerKeyApplyResult: {
            skipped: components["schemas"]["AnswerKeySkipped"][];
            updated: number;
        };
        AnswerKeyCurrent: {
            has_answer: boolean;
            has_explanation: boolean;
        };
        AnswerKeyEstimate: {
            approx_input_tokens: number;
            assumed: boolean;
        };
        AnswerKeyMatchedItem: {
            conflicts: ("answer_exists" | "explanation_exists")[];
            current: components["schemas"]["AnswerKeyCurrent"];
            doc_no: string;
            document_id: number;
            no: number;
            proposed: components["schemas"]["AnswerKeyProposed"];
            title: string;
            warnings: ("fabrication_suspect" | "match_unavailable")[];
        };
        AnswerKeyProcessRequest: {
            engine?: string;
            model?: string | null;
        };
        AnswerKeyProcessStart: {
            job_id: string;
        };
        AnswerKeyProposed: {
            answer: string | null;
            explanation: string | null;
        };
        AnswerKeySkipped: {
            document_id: number;
            reason: string;
        };
        AnswerKeyStatus: {
            error: string | null;
            error_info: components["schemas"]["ErrorInfo"] | null;
            estimate: components["schemas"]["AnswerKeyEstimate"];
            extract_available: boolean;
            extracted_chars: number;
            file_type: string | null;
            filename: string;
            key_id: string;
            matched: components["schemas"]["AnswerKeyMatchedItem"][];
            progress: components["schemas"]["JobProgress"] | null;
            status: "uploaded" | "running" | "done" | "error" | "cancelled";
            target: components["schemas"]["AnswerKeyTarget"];
            unmatched: components["schemas"]["AnswerKeyUnmatched"] | null;
        };
        AnswerKeyTarget: {
            missing_answer: number;
            missing_explanation: number;
            question_total: number;
        };
        AnswerKeyUnmatched: {
            documents: components["schemas"]["AnswerKeyUnmatchedDocument"][];
            numbers: components["schemas"]["AnswerKeyUnmatchedNumber"][];
        };
        AnswerKeyUnmatchedDocument: {
            doc_no: string;
            document_id: number;
            reason: "no_number" | "ambiguous" | "no_item";
            title: string;
        };
        AnswerKeyUnmatchedNumber: {
            no: number;
            reason: "no_document" | "ambiguous";
        };
        AnswerKeyUploadResult: {
            estimate: components["schemas"]["AnswerKeyEstimate"];
            extract_available: boolean;
            extracted_chars: number;
            file_type: string | null;
            filename: string;
            key_id: string;
            run_id: number | null;
            target: components["schemas"]["AnswerKeyTarget"];
        };
        ApiKeyRequest: {
            key: string;
        };
        ApiKeySaved: {
            key_suffix: string;
        };
        AppliedExamBasisRef: {
            doc_no: string;
            document_id: number;
            title: string;
            type: string;
        };
        AppliedExamDiscarded: {
            count: number;
            reason: "invalid_item" | "invalid_answer" | "missing_explanation" | "bad_basis" | "duplicate_of_source";
        };
        AppliedExamEstimate: {
            approx_input_tokens: number;
            assumed: boolean;
        };
        AppliedExamGenerateRequest: {
            engine?: string;
            mode?: "accumulate" | "oneshot";
            model?: string | null;
        };
        AppliedExamGenerateStart: {
            job_id: string;
        };
        AppliedExamHistoryItem: {
            label: string;
            passed: boolean;
            subjects: components["schemas"]["ExamHistorySubject"][];
            taken_at: string;
            total: components["schemas"]["ExamTotal"];
        };
        AppliedExamPrepareRequest: {
            category_ids: number[];
            count: number;
        };
        AppliedExamPrepareResult: {
            estimate: components["schemas"]["AppliedExamEstimate"];
            gen_id: string;
            requested_count: number;
            scope_label: string;
            source_counts: components["schemas"]["AppliedExamSourceCounts"];
        };
        AppliedExamResult: {
            discarded: components["schemas"]["AppliedExamDiscarded"][];
            document_ids: number[];
            generated: number;
            mode: "accumulate" | "oneshot";
            requested: number;
            run_category_id: number;
        };
        AppliedExamResultItem: {
            answer: string | null;
            basis: components["schemas"]["AppliedExamBasisRef"][];
            document_id: number;
            explanation: string | null;
            explanation_extra: string | null;
            is_correct: boolean;
            my_answer: string | null;
            review_note_id: number | null;
            subject_category_id: number;
        };
        AppliedExamSourceCounts: {
            concept: number;
            past_question: number;
            question: number;
        };
        AppliedExamStatus: {
            error: string | null;
            error_info: components["schemas"]["ErrorInfo"] | null;
            gen_id: string;
            progress: components["schemas"]["JobProgress"] | null;
            result: components["schemas"]["AppliedExamResult"] | null;
            status: "prepared" | "running" | "done" | "error" | "cancelled";
        };
        AppliedExamSubmitReport: {
            cut: components["schemas"]["ExamCut"];
            elapsed_seconds: number | null;
            passed: boolean;
            results: components["schemas"]["AppliedExamResultItem"][];
            subjects: components["schemas"]["ExamSubjectReport"][];
            taken_at: string;
            total: components["schemas"]["ExamTotal"];
        };
        AttemptCreate: {
            category_id?: number | null;
            document_id: number;
            mode?: string | null;
            my_answer?: string | null;
            time_spent?: number | null;
        };
        AttemptResult: {
            answer: string | null;
            explanation: string | null;
            explanation_extra: string | null;
            is_correct: boolean;
            review_note_id: number | null;
            srs: components["schemas"]["SrsInfo"] | null;
        };
        BackupOut: {
            created_at: string;
            filename: string;
            id: string;
            size_bytes: number;
        };
        Body_preview_api_import_preview_post: {
            file: string;
            source_file?: string | null;
        };
        Body_upload_answer_key_api_import_answer_key_post: {
            category_id: number;
            file: string;
        };
        CaseDocumentRef: {
            doc_no: string;
            id: number;
            title: string;
        };
        CaseRegression: {
            detail: string | null;
            outcome: "passed" | "still_failing" | "failed_differently" | "unavailable";
            reg_id: string;
            run_at: string;
        };
        CaseSource: {
            filename: string;
            hash12: string;
            path: string;
        };
        CaseSummary: {
            case_id: string;
            count: number;
            created_at: string;
            detail: { [key: string]: unknown; };
            document: components["schemas"]["CaseDocumentRef"] | null;
            engine: string | null;
            has_llm_output: boolean;
            kind: "parse_failed" | "unsupported_format" | "invalid_output" | "fabrication_suspect" | "user_report";
            last_seen_at: string;
            origin: "convert_job" | "fetch_job" | "split_analyze_job" | "gate" | "report";
            preview_ref: string | null;
            regressions: components["schemas"]["CaseRegression"][];
            source: components["schemas"]["CaseSource"] | null;
        };
        CategoryCreate: {
            exam_date?: string | null;
            level_hint?: string | null;
            name: string;
            parent_id?: number | null;
        };
        CategoryDeleteResult: {
            deleted_categories: number;
            reparented: number;
            skipped_duplicates: number;
            unlinked: number;
        };
        CategoryMove: {
            parent_id?: number | null;
            sort_order?: number | null;
        };
        CategoryNode: {
            children: components["schemas"]["CategoryNode"][];
            doc_count: number;
            exam_date: string | null;
            id: number;
            level_hint: string | null;
            name: string;
            parent_id: number | null;
            progress: number | null;
            sort_order: number;
        };
        CategoryNodePipeline: {
            children: components["schemas"]["CategoryNodePipeline"][];
            doc_count: number;
            exam_date: string | null;
            id: number;
            level_hint: string | null;
            name: string;
            parent_id: number | null;
            progress: number | null;
            sort_order: number;
            stage_progress: { [key: string]: components["schemas"]["StageTypeProgress"]; };
        };
        CategoryOut: {
            created_at: string;
            exam_date: string | null;
            id: number;
            level_hint: string | null;
            name: string;
            parent_id: number | null;
            sort_order: number;
        };
        CategoryStatsItem: {
            accuracy: number;
            attempt_count: number;
            category_id: number;
            name: string;
            progress: number | null;
        };
        CategoryUpdate: {
            exam_date?: string | null;
            level_hint?: string | null;
            name?: string | null;
        };
        CertItem: {
            name: string;
            sources: components["schemas"]["CertSource"][];
        };
        CertSource: {
            adapter: string;
            cert_ref: string;
        };
        CleanupChange: {
            doc_no: string;
            exam_ref: string;
            id: number;
            new_title: string;
            old_title: string;
        };
        CleanupConflict: {
            document_ids: number[];
            exam_ref: string;
        };
        CleanupItem: {
            doc_no: string;
            exam_ref: string | null;
            group: string;
            id: number;
            new_title: string | null;
            old_title: string;
            reason: "ok" | "no_number" | "needs_input" | "unchanged" | "excluded";
        };
        CleanupSummary: {
            conflict: number;
            ready: number;
            target: number;
            unresolved: number;
        };
        CommitRequest: {
            decisions?: components["schemas"]["ImportDecision"][];
            preview_id: string;
        };
        CommitResult: {
            categories_created: string[];
            created: number;
            merged: number;
            new_documents: components["schemas"]["NewDocumentRef"][];
            recovered: boolean;
            reissue_linked: number;
            relations_created: number;
            skipped: number;
        };
        ContinueCard: {
            category_id: number;
            document_id: number;
            document_title: string;
            document_type: string;
            done: number;
            path: string;
            total: number;
        };
        ConvertJobStart: {
            job_id: string;
            run_id: number | null;
        };
        ConvertJobStatus: {
            error: string | null;
            error_info: components["schemas"]["ErrorInfo"] | null;
            job_id: string;
            notes: string[];
            progress: components["schemas"]["JobProgress"] | null;
            result_preview_id: string | null;
            status: "running" | "done" | "error" | "cancelled";
        };
        DDayBoostOut: {
            category_id: number;
            d_day: number;
            effective_limit: number;
            exam_date: string;
            multiplier: number;
            name: string;
        };
        DDayItem: {
            category_id: number | null;
            d_day: number;
            exam_date: string;
            id: string | null;
            kind: "category" | "custom";
            name: string;
        };
        DashboardResponse: {
            continue: components["schemas"]["ContinueCard"][];
            ddays: components["schemas"]["DDayItem"][];
            recent: components["schemas"]["RecentStats"];
            today_review: number;
            today_review_minutes: number;
        };
        DocumentBulkRequest: {
            action: "link" | "unlink" | "move" | "delete";
            category_id?: number | null;
            deep?: boolean;
            document_ids: number[];
            to_category_id?: number | null;
        };
        DocumentBulkResult: {
            action: string;
            deleted: number;
            linked: number;
            moved: number;
            requested: number;
            skipped: number;
            unlinked: number;
        };
        DocumentCreate: {
            answer?: string | null;
            choices?: string[] | null;
            content?: string | null;
            content_blocks?: unknown | null;
            difficulty?: number | null;
            explanation?: string | null;
            explanation_blocks?: unknown | null;
            source_detail?: string | null;
            source_id?: number | null;
            title: string;
            type: string;
        };
        DocumentDetail: {
            answer: string | null;
            blocks_version: number | null;
            bookmarked: boolean;
            choices: string[] | null;
            content: string | null;
            content_blocks: { [key: string]: unknown; } | null;
            created_at: string;
            difficulty: number | null;
            doc_no: string;
            exam_ref: string | null;
            explanation: string | null;
            explanation_blocks: { [key: string]: unknown; } | null;
            explanation_extra: string | null;
            forked_from: number | null;
            id: number;
            is_active: boolean;
            relations: components["schemas"]["DocumentRelationOut"][];
            source_detail: string | null;
            source_id: number | null;
            stats: components["schemas"]["DocumentStats"];
            style: { [key: string]: string; } | null;
            tags: string[];
            title: string;
            type: string;
            updated_at: string;
            usages: components["schemas"]["DocumentUsage"][];
        };
        DocumentListItem: {
            bookmarked: boolean;
            created_at: string;
            difficulty: number | null;
            doc_no: string;
            id: number;
            is_active: boolean;
            tags: string[];
            title: string;
            type: string;
            updated_at: string;
            usage_count: number;
        };
        DocumentRelationOut: {
            direction: "from" | "to";
            doc_no: string;
            document_id: number;
            relation: string;
            title: string;
            type: string;
        };
        DocumentSrs: {
            due_date: string | null;
            ease_factor: number;
            interval_days: number;
            repetitions: number;
        };
        DocumentStats: {
            accuracy: number;
            attempts: number;
            last_attempt: components["schemas"]["LastAttempt"] | null;
            recent: boolean[];
            srs: components["schemas"]["DocumentSrs"] | null;
        };
        DocumentStyle: {
            bg?: string | null;
            font?: string | null;
            size?: string | null;
        };
        DocumentUpdate: {
            answer?: string | null;
            choices?: string[] | null;
            content?: string | null;
            content_blocks?: unknown | null;
            difficulty?: number | null;
            explanation?: string | null;
            explanation_blocks?: unknown | null;
            source_detail?: string | null;
            source_id?: number | null;
            style?: components["schemas"]["DocumentStyle"] | null;
            title?: string | null;
        };
        DocumentUsage: {
            category_id: number;
            local_note: string | null;
            path: string;
        };
        DupCandidate: {
            doc_no: string;
            exact: boolean;
            exam_ref: string | null;
            id: number;
            kind: "duplicate" | "reissue" | "similar";
            score: number;
            title: string;
        };
        DuplicateOf: {
            doc_no: string;
            id: number;
            title: string;
        };
        EmbedResolveItem: {
            content: string | null;
            doc_no: string;
            found: boolean;
            id: number | null;
            is_active: boolean | null;
            title: string | null;
            type: string | null;
        };
        EngineModel: {
            id: string;
            label: string;
        };
        EngineStatus: {
            available: boolean;
            billing: "subscription" | "metered";
            default_model: string | null;
            enabled: boolean;
            id: string;
            installable: boolean;
            installed: boolean | null;
            key_registered: boolean | null;
            key_suffix: string | null;
            label: string;
            last_error_kind: string | null;
            last_success_at: string | null;
            logged_in: boolean | null;
            login_pending: boolean | null;
            models: components["schemas"]["EngineModel"][];
            selected_model: string | null;
        };
        ErrorInfo: {
            action: string;
            alternatives: string[] | null;
            fallback_available: boolean;
            fallback_engine: string | null;
            kind: "rate_limit" | "auth" | "not_installed" | "timeout" | "parse_failed" | "invalid_output" | "unsupported_format" | "too_large" | "other" | "interrupted";
            limit_kind: "session" | "daily" | "weekly" | "model" | "overall" | null;
            message: string;
            resets_at: string | null;
        };
        EstimateInfo: {
            approx_input_tokens: number;
            assumed: boolean;
            questions_assumed: number;
        };
        ExamAnswerItem: {
            document_id: number;
            my_answer?: string | null;
            subject_category_id: number;
            time_spent?: number | null;
        };
        ExamContext: {
            cert: string | null;
            dates: string[];
            kind: string | null;
            needs: string[];
            remembered: boolean;
            round: number | null;
            year: number | null;
        };
        ExamContextRequest: {
            cert?: string | null;
            kind?: "필기" | "실기" | null;
            remember_round?: boolean;
            round?: number | null;
            year?: number | null;
        };
        ExamCut: {
            pass_avg?: number;
            subject_min?: number;
        };
        ExamHistoryItem: {
            label: string;
            passed: boolean;
            subjects: components["schemas"]["ExamHistorySubject"][];
            taken_at: string;
            total: components["schemas"]["ExamTotal"];
        };
        ExamHistorySubject: {
            category_id: number;
            failed: boolean;
            name: string;
            score: number;
        };
        ExamItem: {
            adapter: string;
            also_on: string[];
            cert_ref: string | null;
            estimate: components["schemas"]["EstimateInfo"];
            exam_key: string;
            exam_ref: string;
            imported: boolean;
            is_notice: boolean;
            label: string;
            question_count: number | null;
            refs: { [key: string]: string; };
        };
        ExamResultItem: {
            answer: string | null;
            document_id: number;
            explanation: string | null;
            explanation_extra: string | null;
            is_correct: boolean;
            my_answer: string | null;
            review_note_id: number | null;
            subject_category_id: number;
        };
        ExamSessionRequest: {
            cut?: components["schemas"]["ExamCut"] | null;
            order?: "random" | "sequential";
            subjects: components["schemas"]["ExamSubjectRequest"][];
            time_limit_minutes?: number | null;
            types?: ("question" | "past_question")[] | null;
        };
        ExamSessionResponse: {
            cut: components["schemas"]["ExamCut"];
            order: "random" | "sequential";
            subjects: components["schemas"]["ExamSubjectOut"][];
            time_limit_minutes: number;
            total_count: number;
            warnings: string[];
        };
        ExamSubjectOut: {
            category_id: number;
            count: number;
            items: components["schemas"]["QuizQuestionOut"][];
            name: string;
            requested: number | null;
        };
        ExamSubjectReport: {
            category_id: number;
            correct: number;
            count: number;
            failed: boolean;
            name: string;
            score: number;
        };
        ExamSubjectRequest: {
            category_id: number;
            count?: number | null;
        };
        ExamSubmitReport: {
            cut: components["schemas"]["ExamCut"];
            elapsed_seconds: number | null;
            passed: boolean;
            results: components["schemas"]["ExamResultItem"][];
            subjects: components["schemas"]["ExamSubjectReport"][];
            taken_at: string;
            total: components["schemas"]["ExamTotal"];
        };
        ExamSubmitRequest: {
            answers: components["schemas"]["ExamAnswerItem"][];
            cut?: components["schemas"]["ExamCut"] | null;
            elapsed_seconds?: number | null;
        };
        ExamTotal: {
            correct: number;
            count: number;
            score: number;
        };
        ExamsRequest: {
            include_notices?: boolean;
            sources?: components["schemas"]["CertSource"][];
        };
        ExplainDraft: {
            answer: string | null;
            answer_included: boolean;
            explanation: string;
        };
        ExplainJobStart: {
            job_id: string;
        };
        ExplainJobStatus: {
            draft: components["schemas"]["ExplainDraft"] | null;
            error: string | null;
            error_info: components["schemas"]["ErrorInfo"] | null;
            explanation_source: "generated" | null;
            job_id: string;
            progress: components["schemas"]["JobProgress"] | null;
            status: "running" | "done" | "error" | "cancelled";
        };
        ExplainRequest: {
            engine?: string;
            model?: string | null;
        };
        ExplanationExtraJobStatus: {
            error: string | null;
            error_info: components["schemas"]["ErrorInfo"] | null;
            explanation_extra: string | null;
            job_id: string;
            progress: components["schemas"]["JobProgress"] | null;
            status: "running" | "done" | "error" | "cancelled";
        };
        ExplanationExtraRequest: {
            engine?: string;
            model?: string | null;
            overwrite?: boolean;
        };
        FetchImportRequest: {
            adapter: string;
            cert_ref: string;
            engine?: string;
            exam_key?: string | null;
            exam_ref: string;
            model?: string | null;
            source_url?: string | null;
        };
        FetchJobStart: {
            job_id: string;
            run_id: number | null;
        };
        GenDiscarded: {
            count: number;
            reason: string;
        };
        GenEstimate: {
            approx_input_tokens: number;
            assumed: boolean;
        };
        GenGenerateRequest: {
            engine?: string;
            model?: string | null;
        };
        GenGenerateStart: {
            job_id: string;
        };
        GenPrepareRequest: {
            case_ids: string[];
        };
        GenPrepareResult: {
            case_count: number;
            estimate: components["schemas"]["GenEstimate"];
            gen_id: string;
        };
        GenResult: {
            discarded: components["schemas"]["GenDiscarded"][];
            proposal_ids: string[];
        };
        GenStatus: {
            error: string | null;
            error_info: components["schemas"]["ErrorInfo"] | null;
            gen_id: string;
            progress: components["schemas"]["JobProgress"] | null;
            result: components["schemas"]["GenResult"] | null;
            status: "prepared" | "running" | "done" | "error" | "cancelled";
        };
        GroupInput: {
            cert?: string | null;
            key: string;
            kind?: "필기" | "실기" | null;
            round?: number | null;
            year?: number | null;
        };
        GroupOut: {
            cert: string | null;
            cert_suggestion: string | null;
            count: number;
            date: string | null;
            key: string;
            kind: string | null;
            needs: string[];
            round: number | null;
            year: number | null;
        };
        HTTPValidationError: {
            detail: components["schemas"]["ValidationError"][];
        };
        HeatmapItem: {
            count: number;
            date: string;
            goal_met: boolean | null;
        };
        ImportDecision: {
            action: string;
            approve_categories?: (number | string)[];
            approve_reissue?: number[];
            approve_relations?: number[];
            index: number;
            merge_into?: number | null;
            override?: components["schemas"]["ItemOverride"] | null;
        };
        ImportRunAdoptRequest: {
            entries: { [key: string]: unknown; }[];
        };
        ImportRunAdoptResult: {
            created: number;
            skipped: number;
        };
        ImportRunCommit: {
            category_ids: number[];
            created: number;
            document_ids: number[];
            errored: number;
            merged: number;
            preview_id: string | null;
            skipped: number;
        };
        ImportRunDetail: {
            documents: components["schemas"]["ImportRunDocument"][];
            events: components["schemas"]["ImportRunEventItem"][];
            failure_cases: components["schemas"]["ImportRunFailureCase"][];
            preview_available: boolean;
            run: components["schemas"]["ImportRunItem"];
        };
        ImportRunDismissResult: {
            id: number;
            is_active: boolean;
        };
        ImportRunDocument: {
            doc_no: string;
            id: number;
            is_active: boolean;
            title: string;
        };
        ImportRunEventItem: {
            at: string | null;
            detail: { [key: string]: unknown; } | null;
            id: number;
            message: string;
            type: string;
        };
        ImportRunFailureCase: {
            case_id: string;
            count: number;
            kind: string | null;
            last_seen_at: string | null;
        };
        ImportRunFetchRequest: {
            adapter: string | null;
            cert_ref: string | null;
            exam_key: string | null;
            exam_ref: string | null;
            source_url: string | null;
        };
        ImportRunItem: {
            answer_key_id: string | null;
            category_path: string | null;
            committed_at: string | null;
            created_at: string | null;
            error_kind: string | null;
            error_message: string | null;
            id: number;
            is_active: boolean;
            job_id: string | null;
            kind: "convert_file" | "convert_url" | "fetch" | "json_upload" | "answer_key";
            label: string;
            last_event: components["schemas"]["ImportRunLastEvent"] | null;
            preview_available: boolean | null;
            preview_id: string | null;
            source_name: string | null;
            source_url: string | null;
            split_id: string | null;
            status: "queued" | "converting" | "splitting" | "review_ready" | "committing" | "committed" | "failed" | "cancelled" | "expired";
            summary: components["schemas"]["ImportRunSummary"];
            updated_at: string | null;
        };
        ImportRunLastEvent: {
            at: string | null;
            message: string;
            type: string;
        };
        ImportRunPreviewRef: {
            chunk_index: number | null;
            committed_at: string | null;
            preview_id: string;
        };
        ImportRunSummary: {
            category_ids: number[];
            chunks_failed: number | null;
            chunks_total: number | null;
            commits: components["schemas"]["ImportRunCommit"][];
            document_ids: number[];
            fetch_request: components["schemas"]["ImportRunFetchRequest"] | null;
            previews: components["schemas"]["ImportRunPreviewRef"][];
        };
        InstallEngineResponse: {
            installed: boolean;
            version: string | null;
        };
        ItemOverride: {
            answer?: string | null;
            content?: string | null;
            explanation?: string | null;
            title?: string | null;
        };
        JobCancelResult: {
            status: "cancelled";
            usage: components["schemas"]["JobUsage"] | null;
        };
        JobDismissResult: {
            status: "dismissed";
        };
        JobListItem: {
            created_at: string;
            engine: string | null;
            error_info: components["schemas"]["ErrorInfo"] | null;
            finished_at: string | null;
            job_id: string;
            kind: string;
            label: string;
            lane: "bulk" | "interactive";
            model: string | null;
            progress: components["schemas"]["JobProgress"] | null;
            ref: { [key: string]: unknown; };
            run_id: number | null;
            run_label: string | null;
            started_at: string | null;
            status: "running" | "queued" | "done" | "error" | "cancelled" | "interrupted";
        };
        JobListResponse: {
            items: components["schemas"]["JobListItem"][];
            queue: components["schemas"]["JobQueueInfo"];
        };
        JobProgress: {
            detail: string | null;
            elapsed_ms: number;
            eta_ms: number | null;
            last_activity_at: string;
            phase: "fetching" | "downloading" | "preparing" | "llm_running" | "parsing" | "preview_building";
            usage: components["schemas"]["JobUsage"] | null;
        };
        JobQueueInfo: {
            concurrency: number;
            paused: boolean;
        };
        JobUsage: {
            cost_usd: number | null;
            input_tokens: number;
            output_tokens: number;
        };
        LastAttempt: {
            created_at: string;
            is_correct: boolean;
            my_answer: string | null;
        };
        LimitStatus: {
            kind: string | null;
            resets_at: string | null;
        };
        LinkCreate: {
            category_id: number;
            local_note?: string | null;
            sort_order?: number | null;
        };
        LlmStatus: {
            engines: components["schemas"]["EngineStatus"][];
            fallback_policy: "auto" | "ask" | "off";
            limit: components["schemas"]["LimitStatus"] | null;
            priority: string[];
        };
        LoginEngineResponse: {
            status: "started" | "in_progress" | "already_logged_in";
        };
        NewDocumentRef: {
            doc_no: string;
            id: number;
            title: string;
        };
        NoteCreate: {
            content?: string | null;
            content_blocks?: unknown | null;
            title?: string;
        };
        NoteListItem: {
            blocks_version: number;
            created_at: string;
            excerpt: string;
            id: number;
            is_active: boolean;
            title: string;
            updated_at: string;
        };
        NoteOut: {
            blocks_version: number;
            content: string;
            content_blocks: { [key: string]: unknown; };
            created_at: string;
            id: number;
            is_active: boolean;
            title: string;
            updated_at: string;
        };
        NoteUpdate: {
            content?: string | null;
            content_blocks?: unknown | null;
            title?: string | null;
        };
        Page_CaseSummary_: {
            items: components["schemas"]["CaseSummary"][];
            page: number;
            size: number;
            total: number;
        };
        Page_DocumentListItem_: {
            items: components["schemas"]["DocumentListItem"][];
            page: number;
            size: number;
            total: number;
        };
        Page_ImportRunItem_: {
            items: components["schemas"]["ImportRunItem"][];
            page: number;
            size: number;
            total: number;
        };
        Page_NoteListItem_: {
            items: components["schemas"]["NoteListItem"][];
            page: number;
            size: number;
            total: number;
        };
        Page_ReviewNoteOut_: {
            items: components["schemas"]["ReviewNoteOut"][];
            page: number;
            size: number;
            total: number;
        };
        Page_SearchResultItem_: {
            items: components["schemas"]["SearchResultItem"][];
            page: number;
            size: number;
            total: number;
        };
        PreviewItem: {
            answer: string | null;
            choices: string[] | null;
            content: string | null;
            dup_candidates: components["schemas"]["DupCandidate"][];
            dup_stage: number | null;
            duplicate_of: components["schemas"]["DuplicateOf"] | null;
            errors: string[];
            exam_inferred: boolean;
            exam_ref: string | null;
            explanation: string | null;
            index: number;
            status: string;
            suggest_categories: components["schemas"]["SuggestCategoryResult"][];
            suggest_relations: components["schemas"]["SuggestRelationResult"][];
            title: string;
            title_original: string | null;
            type: string | null;
            warnings: string[];
        };
        PreviewMergeRequest: {
            preview_ids: string[];
        };
        PreviewResponse: {
            exam_context: components["schemas"]["ExamContext"] | null;
            items: components["schemas"]["PreviewItem"][];
            preview_id: string;
            recovered: boolean;
            run_id: number | null;
            source: components["schemas"]["PreviewSource"];
            summary: components["schemas"]["PreviewSummary"];
        };
        PreviewSource: {
            duplicate_source: boolean;
            filename: string | null;
        };
        PreviewSummary: {
            duplicate_suspect: number;
            error: number;
            exam_unidentified: number;
            ok: number;
            reissue: number;
            similar: number;
            total: number;
            warning: number;
        };
        ProposalApplyResult: {
            applied: boolean;
            kind: "casebook" | "prompt_edit" | "code_issue";
            result: { [key: string]: unknown; };
        };
        ProposalDetail: {
            case_ids: string[];
            created_at: string;
            decided_at: string | null;
            kind: "casebook" | "prompt_edit" | "code_issue";
            payload: { [key: string]: unknown; };
            policy_check: "ok" | "violation" | null;
            preview_after: string | null;
            proposal_id: string;
            rationale: string;
            status: "pending" | "applied" | "rejected" | "acknowledged";
            title: string;
        };
        ProposalRejectResult: {
            status: "pending" | "applied" | "rejected" | "acknowledged";
        };
        ProposalSummary: {
            case_ids: string[];
            created_at: string;
            decided_at: string | null;
            kind: "casebook" | "prompt_edit" | "code_issue";
            proposal_id: string;
            rationale: string;
            status: "pending" | "applied" | "rejected" | "acknowledged";
            title: string;
        };
        QnetKeyRequest: {
            key: string;
        };
        QnetKeyResponse: {
            key_registered: boolean;
            key_suffix: string | null;
        };
        QueuePauseResult: {
            paused: boolean;
        };
        QuizQuestionOut: {
            choices: string[] | null;
            content: string | null;
            difficulty: number | null;
            doc_no: string;
            document_id: number;
            title: string;
            type: string;
        };
        QuizSessionRequest: {
            category_id?: number | null;
            count?: number | null;
            document_ids?: number[] | null;
            mode?: "sequential" | "random" | "wrong_only" | "bookmarked";
            types?: ("question" | "past_question")[] | null;
        };
        QuizSessionResponse: {
            category_id: number | null;
            items: components["schemas"]["QuizQuestionOut"][];
            mode: "sequential" | "random" | "wrong_only" | "bookmarked";
        };
        RecentStats: {
            accuracy_7d: number;
            attempts_7d: number;
        };
        RegPrepareRequest: {
            case_ids: string[];
        };
        RegPrepareResult: {
            case_count: number;
            estimate: components["schemas"]["GenEstimate"];
            reg_id: string;
        };
        RegResultItem: {
            case_id: string;
            detail: string | null;
            outcome: "passed" | "still_failing" | "failed_differently" | "unavailable";
        };
        RegRunRequest: {
            engine?: string;
            model?: string | null;
        };
        RegRunStart: {
            job_id: string;
        };
        RegStatus: {
            error: string | null;
            error_info: components["schemas"]["ErrorInfo"] | null;
            progress: components["schemas"]["JobProgress"] | null;
            reg_id: string;
            results: components["schemas"]["RegResultItem"][];
            status: "prepared" | "running" | "done" | "error" | "cancelled";
        };
        RegenerateDraft: {
            answer: string | null;
            choices: string[] | null;
            content: string | null;
            difficulty: number | null;
            explanation: string | null;
            tags: string[];
            title: string | null;
        };
        RegenerateJobStart: {
            job_id: string;
        };
        RegenerateJobStatus: {
            draft: components["schemas"]["RegenerateDraft"] | null;
            error: string | null;
            error_info: components["schemas"]["ErrorInfo"] | null;
            job_id: string;
            progress: components["schemas"]["JobProgress"] | null;
            status: "running" | "done" | "error" | "cancelled";
        };
        RegenerateRequest: {
            engine?: string;
            model?: string | null;
            reason: string;
        };
        RelationCreate: {
            relation?: string;
            to_document_id: number;
        };
        ResolveEmbedsRequest: {
            doc_nos: string[];
        };
        ResolveEmbedsResponse: {
            items: components["schemas"]["EmbedResolveItem"][];
        };
        RestoreRequest: {
            confirm: string;
        };
        RestoreResult: {
            pre_restore_backup: string;
            restored_from: string;
        };
        ReviewNoteDocSummary: {
            category_path: string | null;
            doc_no: string;
            id: number;
            title: string;
            type: string;
        };
        ReviewNoteOut: {
            created_at: string;
            document: components["schemas"]["ReviewNoteDocSummary"];
            document_id: number;
            id: number;
            is_resolved: boolean;
            note: string | null;
            updated_at: string;
            wrong_reason: string | null;
        };
        ReviewNoteUpdate: {
            is_resolved?: boolean | null;
            note?: string | null;
            wrong_reason?: string | null;
        };
        ScanResult: {
            created: number;
        };
        SearchResultItem: {
            doc_no: string;
            document_id: number;
            snippet: string;
            title: string;
            type: string;
        };
        SimilarTagPair: {
            a: components["schemas"]["SimilarTagRef"];
            b: components["schemas"]["SimilarTagRef"];
            reason: "space" | "case" | "edit1";
        };
        SimilarTagRef: {
            doc_count: number;
            id: number;
            name: string;
        };
        SplitAnalyzeRequest: {
            engine?: string;
            model?: string | null;
        };
        SplitAnalyzeStart: {
            job_id: string;
        };
        SplitChunk: {
            chars: number;
            chunk_id: string;
            end: number;
            estimate: components["schemas"]["SplitEstimate"];
            head: string;
            label: string;
            start: number;
        };
        SplitEnqueueJobItem: {
            chunk_ids: string[];
            job_id: string;
            label: string;
        };
        SplitEnqueueRequest: {
            category_paths?: { [key: string]: string; } | null;
            selections: string[][];
        };
        SplitEnqueueResult: {
            jobs: components["schemas"]["SplitEnqueueJobItem"][];
        };
        SplitEstimate: {
            approx_input_tokens: number;
            assumed: boolean;
        };
        SplitReuse: {
            split_id: string;
        };
        SplitStartResult: {
            analyze_estimate: components["schemas"]["SplitEstimate"];
            chunks: components["schemas"]["SplitChunk"][];
            confidence: "ok" | "uncertain";
            fallback: "even_split" | null;
            reuse: components["schemas"]["SplitReuse"] | null;
            run_id: number | null;
            source_chars: number;
            split_id: string;
        };
        SplitStateResponse: {
            analyze_estimate: components["schemas"]["SplitEstimate"];
            chunks: components["schemas"]["SplitChunk"][];
            confidence: "ok" | "uncertain";
            error_info: components["schemas"]["ErrorInfo"] | null;
            fallback: "even_split" | null;
            progress: components["schemas"]["JobProgress"] | null;
            reuse: components["schemas"]["SplitReuse"] | null;
            source_chars: number;
            split_id: string;
            status: "ready" | "analyzing" | "analyzed" | "error" | "cancelled";
        };
        SrsAnswerRequest: {
            document_id: number;
            q: number;
        };
        SrsAnswerResult: {
            due_date: string | null;
            ease_factor: number;
            interval_days: number;
        };
        SrsCardOut: {
            ahead: boolean;
            answer: string | null;
            choices: string[] | null;
            content: string | null;
            difficulty: number | null;
            doc_no: string;
            document_id: number;
            due_date: string | null;
            ease_factor: number;
            explanation: string | null;
            explanation_extra: string | null;
            has_review_note: boolean;
            interval_days: number;
            repetitions: number;
            title: string;
            type: string;
        };
        SrsInfo: {
            due_date: string | null;
        };
        SrsSummary: {
            dday_boost: components["schemas"]["DDayBoostOut"] | null;
            today_due: number;
            tomorrow_due: number;
        };
        StageTypeProgress: {
            done: number;
            total: number;
        };
        StreakGoal: {
            minutes: number | null;
            questions: number | null;
        };
        StreakResponse: {
            best_streak: number;
            current_streak: number;
            today: components["schemas"]["StreakToday"];
        };
        StreakToday: {
            goal: components["schemas"]["StreakGoal"];
            goal_met: boolean;
            minutes: number;
            questions: number;
        };
        StudyEventRequest: {
            action: "complete" | "position";
            category_id: number;
            document_id: number;
        };
        StudyTrackDocument: {
            doc_no: string;
            document_id: number;
            sort_order: number;
            status: string;
            title: string;
            type: string;
        };
        StudyTrackResponse: {
            category_id: number;
            category_name: string;
            items: components["schemas"]["StudyTrackDocument"][];
            resume_document_id: number | null;
        };
        SubjectRangeIn: {
            from: number;
            name: string;
            to: number;
        };
        SubjectRangeOut: {
            from: number;
            name: string;
            support: number;
            to: number;
        };
        SuggestCategoryResult: {
            category_id: number | null;
            container: boolean | null;
            exists: boolean;
            path: string;
        };
        SuggestRelationResult: {
            doc_no: string;
            document_id: number | null;
            found: boolean;
        };
        SuggestionApplyRequest: {
            approve?: number[];
            reject?: number[];
        };
        SuggestionApplyResult: {
            approved: number;
            rejected: number;
        };
        SuggestionOut: {
            category_id: number;
            category_path: string;
            created_at: string;
            doc_no: string;
            document_id: number;
            id: number;
            tag_rule_id: number | null;
            tag_rule_query: string | null;
            title: string;
        };
        TagMergeRequest: {
            from_id: number;
            to_id: number;
        };
        TagMergeResult: {
            merged_documents: number;
            removed_tag_id: number;
        };
        TagOut: {
            id: number;
            name: string;
            rule_count: number;
            usage_count: number;
        };
        TagRename: {
            name: string;
        };
        TagRuleCreate: {
            category_id: number;
            mode?: "suggest" | "auto";
            tag_query: string;
        };
        TagRuleOut: {
            category_id: number;
            category_path: string;
            created_at: string;
            id: number;
            mode: string;
            tag_query: string;
        };
        TagRuleUpdate: {
            category_id?: number | null;
            mode?: "suggest" | "auto" | null;
            tag_query?: string | null;
        };
        TagsReplace: {
            tags?: string[];
        };
        TitleCleanupApplyRequest: {
            exclude_ids?: number[];
            expected_ready: number;
            groups?: components["schemas"]["GroupInput"][];
            subjects?: { [key: string]: { [key: string]: components["schemas"]["SubjectRangeIn"][]; }; };
        };
        TitleCleanupApplyResult: {
            changes: components["schemas"]["CleanupChange"][];
            skipped: number;
            unchanged: number;
            updated: number;
        };
        TitleCleanupPreview: {
            conflicts: components["schemas"]["CleanupConflict"][];
            groups: components["schemas"]["GroupOut"][];
            items: components["schemas"]["CleanupItem"][];
            subject_proposal: { [key: string]: { [key: string]: components["schemas"]["SubjectRangeOut"][]; }; };
            summary: components["schemas"]["CleanupSummary"];
        };
        TitleCleanupRequest: {
            exclude_ids?: number[];
            groups?: components["schemas"]["GroupInput"][];
            subjects?: { [key: string]: { [key: string]: components["schemas"]["SubjectRangeIn"][]; }; };
        };
        TrashEmptyResult: {
            deleted: number;
            freed_bytes: number;
            skipped: number;
        };
        TrashImageEntry: {
            bytes: number;
            filename: string;
            modified_at: string;
        };
        TrashImagesReport: {
            min_age_days: number;
            orphans: components["schemas"]["TrashImageEntry"][];
            other_files: number;
            recent_skipped: number;
            referenced: number;
            total_files: number;
            trash_dir: string;
            trashed: components["schemas"]["TrashImageEntry"][];
        };
        TrashImagesRequest: {
            filenames: string[];
        };
        TrashMoveResult: {
            moved: number;
            skipped: number;
        };
        TrashRestoreResult: {
            restored: number;
            skipped: number;
        };
        UnlinkResult: {
            unlinked: number;
        };
        UploadResult: {
            url: string;
        };
        ValidationError: {
            ctx: { [key: string]: unknown; };
            input: unknown;
            loc: (string | number)[];
            msg: string;
            type: string;
        };
        WeaknessItem: {
            accuracy: number;
            attempts: number;
            category_path: string | null;
            doc_no: string;
            document_id: number;
            title: string;
            type: string;
        };
        WebEmbedPreviewRequest: {
            url: string;
        };
        WebEmbedPreviewResponse: {
            description: string | null;
            favicon: string | null;
            fetched_at: string;
            image: string | null;
            site_name: string | null;
            title: string | null;
            url: string;
        };
    };
}
