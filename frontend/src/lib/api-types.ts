// Made by `npm run api-types`. Do not edit by hand.

export interface paths {
    "/api/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Health
         * @description Used by the start script to know when the app is ready.
         */
        get: operations["health_api_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/people": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** People */
        get: operations["people_api_auth_people_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Login */
        post: operations["login_api_auth_login_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Logout */
        post: operations["logout_api_auth_logout_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Me */
        get: operations["me_api_auth_me_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/departments": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Departments */
        get: operations["departments_api_departments_get"];
        put?: never;
        /**
         * Add Department
         * @description A department added here can join events. It has no HOD, so it cannot host one.
         */
        post: operations["add_department_api_departments_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/clubs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Clubs */
        get: operations["clubs_api_clubs_get"];
        put?: never;
        /** Add Club */
        post: operations["add_club_api_clubs_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/categories": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Categories */
        get: operations["categories_api_categories_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/academic-years": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Academic Years */
        get: operations["academic_years_api_academic_years_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/faculty": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Faculty */
        get: operations["faculty_api_faculty_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Events */
        get: operations["list_events_api_events_get"];
        put?: never;
        /** Add Event */
        post: operations["add_event_api_events_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/events/queue": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Event Queue */
        get: operations["event_queue_api_events_queue_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/events/{event_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Event */
        get: operations["read_event_api_events__event_id__get"];
        put?: never;
        post?: never;
        /** Delete Event */
        delete: operations["delete_event_api_events__event_id__delete"];
        options?: never;
        head?: never;
        /** Change Event */
        patch: operations["change_event_api_events__event_id__patch"];
        trace?: never;
    };
    "/api/events/{event_id}/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Approve Event */
        post: operations["approve_event_api_events__event_id__approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/events/{event_id}/return": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Return Event */
        post: operations["return_event_api_events__event_id__return_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/events/{event_id}/resubmit": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Resubmit Event */
        post: operations["resubmit_event_api_events__event_id__resubmit_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/events/{event_id}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Restore Event */
        post: operations["restore_event_api_events__event_id__restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/events/{event_id}/team": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Set Team */
        put: operations["set_team_api_events__event_id__team_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/calendar": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Calendar */
        get: operations["calendar_api_calendar_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/calendar/{day}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Calendar Day
         * @description The events on one day, with the details that lists show.
         */
        get: operations["calendar_day_api_calendar__day__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/events/{event_id}/documents": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Add Document */
        post: operations["add_document_api_events__event_id__documents_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/documents/{document_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Document */
        get: operations["read_document_api_documents__document_id__get"];
        put?: never;
        post?: never;
        /** Remove Document */
        delete: operations["remove_document_api_documents__document_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/documents/{document_id}/file": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Open File */
        get: operations["open_file_api_documents__document_id__file_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/documents/{document_id}/text": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Text */
        get: operations["read_text_api_documents__document_id__text_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Correct Text */
        patch: operations["correct_text_api_documents__document_id__text_patch"];
        trace?: never;
    };
    "/api/events/{event_id}/resource-persons": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Save Resource Persons */
        put: operations["save_resource_persons_api_events__event_id__resource_persons_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/ai/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Ai Status */
        get: operations["ai_status_api_ai_status_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/ai/mode": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Set Ai Mode */
        put: operations["set_ai_mode_api_ai_mode_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/chat": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Chat */
        get: operations["read_chat_api_chat_get"];
        put?: never;
        post?: never;
        /** Clear Chat */
        delete: operations["clear_chat_api_chat_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/chat/files": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Attach File */
        post: operations["attach_file_api_chat_files_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/chat/messages": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Send Message
         * @description Events: status, text, clear, citations, done, and error if it fails part-way.
         */
        post: operations["send_message_api_chat_messages_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/proposals/{proposal_id}/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Approve Proposal
         * @description Returns the changed event, or nothing when it was deleted.
         */
        post: operations["approve_proposal_api_proposals__proposal_id__approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/proposals/{proposal_id}/reject": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Reject Proposal */
        post: operations["reject_proposal_api_proposals__proposal_id__reject_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Reports */
        get: operations["list_reports_api_reports_get"];
        put?: never;
        /** Add Report */
        post: operations["add_report_api_reports_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/count": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Count Events
         * @description How many events meet the conditions, before their files are read. A text condition
         *     takes one request to the model for each of them.
         */
        post: operations["count_events_api_reports_count_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/{report_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Report */
        get: operations["read_report_api_reports__report_id__get"];
        put?: never;
        post?: never;
        /** Delete Report */
        delete: operations["delete_report_api_reports__report_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/{report_id}/run": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Run Report
         * @description Without a text condition the result is ready at once.
         */
        post: operations["run_report_api_reports__report_id__run_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/{report_id}/file": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Save Report */
        get: operations["save_report_api_reports__report_id__file_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** ActivityOut */
        ActivityOut: {
            /** Id */
            id: number;
            /** Action */
            action: string;
            by: components["schemas"]["Ref"];
            /** At */
            at: string;
            /** Before */
            before: {
                [key: string]: unknown;
            } | null;
            /** After */
            after: {
                [key: string]: unknown;
            } | null;
            /** Via Assistant */
            via_assistant: boolean;
        };
        /** AiChoice */
        AiChoice: {
            /**
             * Mode
             * @enum {string}
             */
            mode: "groq" | "ollama";
            /** Local Model */
            local_model: string | null;
        };
        /** AiMode */
        AiMode: {
            /**
             * Mode
             * @enum {string}
             */
            mode: "groq" | "ollama";
            /** Model */
            model?: string | null;
        };
        /** AiStatus */
        AiStatus: {
            /**
             * Mode
             * @enum {string}
             */
            mode: "groq" | "ollama";
            /** Local Model */
            local_model: string | null;
            groq: components["schemas"]["GroqStatus"];
            ollama: components["schemas"]["OllamaStatus"];
        };
        /** Approval */
        Approval: {
            /** Version */
            version: number;
            /** In Charge Id */
            in_charge_id?: number | null;
            /**
             * Member Ids
             * @default []
             */
            member_ids: number[];
        };
        /** Body_add_document_api_events__event_id__documents_post */
        Body_add_document_api_events__event_id__documents_post: {
            /**
             * File
             * Format: binary
             */
            file: string;
            /**
             * Type
             * @enum {string}
             */
            type: "circular" | "profile" | "attendance" | "report" | "other";
            /** Participant Count */
            participant_count?: number | null;
        };
        /** Body_attach_file_api_chat_files_post */
        Body_attach_file_api_chat_files_post: {
            /**
             * File
             * Format: binary
             */
            file: string;
        };
        /** CalendarEvent */
        CalendarEvent: {
            /** Id */
            id: number;
            /** Title */
            title: string;
            /**
             * Start Date
             * Format: date
             */
            start_date: string;
            /**
             * End Date
             * Format: date
             */
            end_date: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "waiting" | "upcoming" | "complete" | "missing";
        };
        /** CategoryEntry */
        CategoryEntry: {
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Needs Resource Person */
            needs_resource_person: boolean;
        };
        /** Change */
        Change: {
            /** Field */
            field: string;
            /** Before */
            before: string | null;
            /** After */
            after: string | null;
        };
        /**
         * Changes
         * @description Only the fields that are sent are changed.
         */
        Changes: {
            /** Version */
            version: number;
            /** Title */
            title?: string | null;
            /** Start Date */
            start_date?: string | null;
            /** End Date */
            end_date?: string | null;
            /** Department Ids */
            department_ids?: number[] | null;
            /** Club Ids */
            club_ids?: number[] | null;
            /** Category Id */
            category_id?: number | null;
            /** Venue */
            venue?: string | null;
        };
        /** Chat */
        Chat: {
            /** Messages */
            messages: components["schemas"]["MessageOut"][];
            /** Waiting */
            waiting: components["schemas"]["ProposalOut"][];
        };
        /**
         * Citation
         * @description An event, or a passage of a file when `document_id` is given.
         */
        Citation: {
            /** N */
            n: number;
            /** Event Id */
            event_id: number;
            /** Title */
            title: string;
            /** Document Id */
            document_id?: number | null;
            /** Page */
            page?: number | null;
            /** Text */
            text?: string | null;
        };
        /**
         * Conditions
         * @description An empty list or None means that anything is accepted.
         */
        Conditions: {
            /** From */
            from?: string | null;
            /** To */
            to?: string | null;
            /** When */
            when?: ("past" | "upcoming") | null;
            /**
             * Department Ids
             * @default []
             */
            department_ids: number[];
            /**
             * Club Ids
             * @default []
             */
            club_ids: number[];
            /**
             * Category Ids
             * @default []
             */
            category_ids: number[];
            /**
             * Faculty Ids
             * @default []
             */
            faculty_ids: number[];
            /** Resource Person Type */
            resource_person_type?: ("industry" | "academic" | "government" | "other") | null;
            /** Missing */
            missing?: ("any" | "circular" | "profile" | "attendance" | "report") | null;
            /** Text Condition */
            text_condition?: string | null;
        };
        /** Correction */
        Correction: {
            /** Page */
            page: number;
            /** Text */
            text: string;
        };
        /** Count */
        Count: {
            /** Events */
            events: number;
        };
        /** DepartmentEntry */
        DepartmentEntry: {
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Full Name */
            full_name: string;
        };
        /** DepartmentPeople */
        DepartmentPeople: {
            /** Id */
            id: number;
            /** Code */
            code: string;
            /** Name */
            name: string;
            /** People */
            people: components["schemas"]["PersonOption"][];
        };
        /** DepartmentRef */
        DepartmentRef: {
            /** Id */
            id: number;
            /** Code */
            code: string;
            /** Name */
            name: string;
        };
        /** DocumentOut */
        DocumentOut: {
            /** Id */
            id: number;
            /** Event Id */
            event_id: number;
            /**
             * Type
             * @enum {string}
             */
            type: "circular" | "profile" | "attendance" | "report" | "other";
            /** Name */
            name: string;
            /** Size Bytes */
            size_bytes: number;
            /** Participant Count */
            participant_count: number | null;
            /**
             * Index Status
             * @enum {string}
             */
            index_status: "queued" | "reading" | "ready" | "check_text" | "failed";
            /** Index Error */
            index_error: string | null;
            uploaded_by: components["schemas"]["Ref"];
            /** Uploaded At */
            uploaded_at: string;
        };
        /** DocumentText */
        DocumentText: {
            document: components["schemas"]["DocumentOut"];
            /** Can Correct */
            can_correct: boolean;
            /** Pages */
            pages: components["schemas"]["PageOut"][];
        };
        /** EventDetails */
        EventDetails: {
            /** Id */
            id: number;
            /** Title */
            title: string;
            /**
             * Start Date
             * Format: date
             */
            start_date: string;
            /**
             * End Date
             * Format: date
             */
            end_date: string;
            /** Academic Year */
            academic_year: number;
            host_department: components["schemas"]["Ref"];
            /** Departments */
            departments: components["schemas"]["Ref"][];
            /** Clubs */
            clubs: components["schemas"]["Ref"][];
            category: components["schemas"]["Ref"] | null;
            /** Venue */
            venue: string | null;
            /**
             * State
             * @enum {string}
             */
            state: "pending" | "returned" | "approved";
            /** Return Reason */
            return_reason: string | null;
            /**
             * When
             * @enum {string}
             */
            when: "upcoming" | "past";
            created_by: components["schemas"]["Ref"];
            team: components["schemas"]["Team"];
            files: components["schemas"]["Files"];
            /** Version */
            version: number;
            /** Can */
            can: string[];
            hod: components["schemas"]["Ref"] | null;
            /** Documents */
            documents: components["schemas"]["DocumentOut"][];
            /** Resource Persons */
            resource_persons: components["schemas"]["ResourcePersonOut"][];
            /** Activity */
            activity: components["schemas"]["ActivityOut"][];
        };
        /** EventList */
        EventList: {
            /** Items */
            items: components["schemas"]["EventOut"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
        };
        /** EventOut */
        EventOut: {
            /** Id */
            id: number;
            /** Title */
            title: string;
            /**
             * Start Date
             * Format: date
             */
            start_date: string;
            /**
             * End Date
             * Format: date
             */
            end_date: string;
            /** Academic Year */
            academic_year: number;
            host_department: components["schemas"]["Ref"];
            /** Departments */
            departments: components["schemas"]["Ref"][];
            /** Clubs */
            clubs: components["schemas"]["Ref"][];
            category: components["schemas"]["Ref"] | null;
            /** Venue */
            venue: string | null;
            /**
             * State
             * @enum {string}
             */
            state: "pending" | "returned" | "approved";
            /** Return Reason */
            return_reason: string | null;
            /**
             * When
             * @enum {string}
             */
            when: "upcoming" | "past";
            created_by: components["schemas"]["Ref"];
            team: components["schemas"]["Team"];
            files: components["schemas"]["Files"];
            /** Version */
            version: number;
            /** Can */
            can: string[];
        };
        /** FacultyEntry */
        FacultyEntry: {
            /** Id */
            id: number;
            /** Name */
            name: string;
            department: components["schemas"]["Ref"];
            /** Is Hod */
            is_hod: boolean;
            /** Event Count */
            event_count: number;
        };
        /** Files */
        Files: {
            /**
             * Circular
             * @enum {string}
             */
            circular: "added" | "missing" | "not_due" | "not_needed";
            /**
             * Profile
             * @enum {string}
             */
            profile: "added" | "missing" | "not_due" | "not_needed";
            /**
             * Attendance
             * @enum {string}
             */
            attendance: "added" | "missing" | "not_due" | "not_needed";
            /**
             * Report
             * @enum {string}
             */
            report: "added" | "missing" | "not_due" | "not_needed";
        };
        /** GroqStatus */
        GroqStatus: {
            /** Ready */
            ready: boolean;
            /** Model */
            model: string;
            /** Problem */
            problem: string | null;
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** Health */
        Health: {
            /**
             * App
             * @default kiot-event-tracker
             */
            app: string;
            /**
             * Status
             * @default ok
             */
            status: string;
        };
        /** LoginRequest */
        LoginRequest: {
            /** User Id */
            user_id: number;
        };
        /** Me */
        Me: {
            /** Id */
            id: number;
            /** Name */
            name: string;
            department: components["schemas"]["DepartmentRef"];
            /** Is Hod */
            is_hod: boolean;
            /** Ai Mode */
            ai_mode: string;
            /** Local Model */
            local_model: string | null;
        };
        /** MessageOut */
        MessageOut: {
            /** Id */
            id: number;
            /**
             * Role
             * @enum {string}
             */
            role: "user" | "assistant";
            /** Text */
            text: string;
            /** Citations */
            citations: components["schemas"]["Citation"][];
            /** Model */
            model: string | null;
            /** Local */
            local: boolean;
            /** At */
            at: string;
            /** Proposals */
            proposals: components["schemas"]["ProposalOut"][];
            /** Reports */
            reports: components["schemas"]["ReportCard"][];
        };
        /** NewEntry */
        NewEntry: {
            /** Name */
            name: string;
        };
        /** NewEvent */
        NewEvent: {
            /** Title */
            title: string;
            /**
             * Start Date
             * Format: date
             */
            start_date: string;
            /**
             * End Date
             * Format: date
             */
            end_date: string;
            /** Department Ids */
            department_ids: number[];
            /**
             * Club Ids
             * @default []
             */
            club_ids: number[];
            /** Category Id */
            category_id?: number | null;
            /** Venue */
            venue?: string | null;
        };
        /** NewReport */
        NewReport: {
            /** Question */
            question: string;
            /**
             * @default {
             *       "department_ids": [],
             *       "club_ids": [],
             *       "category_ids": [],
             *       "faculty_ids": []
             *     }
             */
            conditions: components["schemas"]["Conditions"];
        };
        /** NotChecked */
        NotChecked: {
            /** Event Id */
            event_id: number;
            /** Title */
            title: string;
            /**
             * Start Date
             * Format: date
             */
            start_date: string;
            /**
             * Reason
             * @enum {string}
             */
            reason: "no_profile" | "not_confirmed" | "no_files" | "not_quoted" | "ai_limit" | "ai_failed";
        };
        /** OllamaStatus */
        OllamaStatus: {
            /** Ready */
            ready: boolean;
            /** Models */
            models: string[];
            /** Problem */
            problem: string | null;
        };
        /** PageOut */
        PageOut: {
            /** Page */
            page: number;
            /** Text */
            text: string;
            /**
             * Source
             * @enum {string}
             */
            source: "typed" | "ocr" | "corrected";
            /** Ocr Confidence */
            ocr_confidence: number | null;
            /** Unclear */
            unclear: boolean;
        };
        /** PersonOption */
        PersonOption: {
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Is Hod */
            is_hod: boolean;
        };
        /** ProposalOut */
        ProposalOut: {
            /** Id */
            id: string;
            /**
             * Tool
             * @enum {string}
             */
            tool: "create_event" | "update_event" | "delete_event" | "review_event" | "assign_team" | "upload_document";
            /** Event Id */
            event_id: number | null;
            /** Summary */
            summary: string;
            /** Changes */
            changes: components["schemas"]["Change"][];
            /** Values */
            values: {
                [key: string]: unknown;
            };
            /**
             * State
             * @enum {string}
             */
            state: "waiting" | "approved" | "rejected" | "expired";
            /** Expires At */
            expires_at: string;
        };
        /** Question */
        Question: {
            /** Text */
            text: string;
            /**
             * Staged File Ids
             * @default []
             */
            staged_file_ids: string[];
        };
        /** Queue */
        Queue: {
            /** To Approve */
            to_approve: components["schemas"]["EventOut"][];
            /** To Allocate */
            to_allocate: components["schemas"]["EventOut"][];
        };
        /** Ref */
        Ref: {
            /** Id */
            id: number;
            /** Name */
            name: string;
        };
        /** ReportCard */
        ReportCard: {
            /** Id */
            id: number;
            /** Question */
            question: string;
            /**
             * Status
             * @enum {string}
             */
            status: "draft" | "running" | "ready" | "failed";
        };
        /** ReportOut */
        ReportOut: {
            /** Id */
            id: number;
            /** Question */
            question: string;
            /**
             * Status
             * @enum {string}
             */
            status: "draft" | "running" | "ready" | "failed";
            /** Created At */
            created_at: string;
            /** Finished At */
            finished_at: string | null;
            /** Found */
            found: number | null;
            conditions: components["schemas"]["Conditions"];
            /** In Words */
            in_words: string[];
            result: components["schemas"]["Result"] | null;
        };
        /** ReportSummary */
        ReportSummary: {
            /** Id */
            id: number;
            /** Question */
            question: string;
            /**
             * Status
             * @enum {string}
             */
            status: "draft" | "running" | "ready" | "failed";
            /** Created At */
            created_at: string;
            /** Finished At */
            finished_at: string | null;
            /** Found */
            found: number | null;
        };
        /** ResourcePersonIn */
        ResourcePersonIn: {
            /** Name */
            name: string;
            /** Designation */
            designation?: string | null;
            /** Organisation */
            organisation?: string | null;
            /**
             * Type
             * @enum {string}
             */
            type: "industry" | "academic" | "government" | "other";
            /** Document Id */
            document_id?: number | null;
        };
        /** ResourcePersonOut */
        ResourcePersonOut: {
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Designation */
            designation: string | null;
            /** Organisation */
            organisation: string | null;
            /**
             * Type
             * @enum {string}
             */
            type: "industry" | "academic" | "government" | "other";
            /** Document Id */
            document_id: number | null;
            /** Confirmed */
            confirmed: boolean;
        };
        /** ResourcePersons */
        ResourcePersons: {
            /** People */
            people: components["schemas"]["ResourcePersonIn"][];
        };
        /** Result */
        Result: {
            /**
             * Checked
             * @default 0
             */
            checked: number;
            /**
             * Total
             * @default 0
             */
            total: number;
            /**
             * Rows
             * @default []
             */
            rows: components["schemas"]["Row"][];
            /**
             * Not Checked
             * @default []
             */
            not_checked: components["schemas"]["NotChecked"][];
            /** Error */
            error?: string | null;
        };
        /** Return */
        Return: {
            /** Version */
            version: number;
            /** Reason */
            reason: string;
        };
        /** Row */
        Row: {
            /** Event Id */
            event_id: number;
            /** Title */
            title: string;
            /**
             * Start Date
             * Format: date
             */
            start_date: string;
            /**
             * End Date
             * Format: date
             */
            end_date: string;
            /** Department */
            department: string;
            /** Departments */
            departments: string[];
            /** People */
            people: components["schemas"]["SpeakerRow"][];
            /** Missing */
            missing: string[];
            source: components["schemas"]["Source"] | null;
        };
        /**
         * Run
         * @description Leave the conditions out to run the report again as it is.
         */
        Run: {
            conditions?: components["schemas"]["Conditions"] | null;
        };
        /** Source */
        Source: {
            /** Document Id */
            document_id: number;
            /** Document */
            document: string;
            /** Page */
            page: number;
            /** Quote */
            quote?: string | null;
        };
        /** SpeakerRow */
        SpeakerRow: {
            /** Name */
            name: string;
            /** Designation */
            designation: string | null;
            /** Organisation */
            organisation: string | null;
            /** Type */
            type: string;
            source: components["schemas"]["Source"] | null;
        };
        /** StagedFileOut */
        StagedFileOut: {
            /** Staged File Id */
            staged_file_id: string;
            /** Name */
            name: string;
        };
        /** Team */
        Team: {
            in_charge: components["schemas"]["Ref"] | null;
            /** Members */
            members: components["schemas"]["Ref"][];
        };
        /** TeamChange */
        TeamChange: {
            /** Version */
            version: number;
            /** In Charge Id */
            in_charge_id: number | null;
            /** Member Ids */
            member_ids: number[];
        };
        /** ValidationError */
        ValidationError: {
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
            /** Input */
            input?: unknown;
            /** Context */
            ctx?: Record<string, never>;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    health_api_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Health"];
                };
            };
        };
    };
    people_api_auth_people_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DepartmentPeople"][];
                };
            };
        };
    };
    login_api_auth_login_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LoginRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Me"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    logout_api_auth_logout_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    me_api_auth_me_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Me"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    departments_api_departments_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DepartmentEntry"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_department_api_departments_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NewEntry"];
            };
        };
        responses: {
            /** @description OK */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DepartmentEntry"];
                };
            };
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DepartmentEntry"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    clubs_api_clubs_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Ref"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_club_api_clubs_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NewEntry"];
            };
        };
        responses: {
            /** @description OK */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Ref"];
                };
            };
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Ref"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    categories_api_categories_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CategoryEntry"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    academic_years_api_academic_years_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": number[];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    faculty_api_faculty_get: {
        parameters: {
            query?: {
                academic_year?: number | null;
            };
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FacultyEntry"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_events_api_events_get: {
        parameters: {
            query?: {
                scope?: "mine" | "department" | "all" | "sent";
                when?: ("upcoming" | "past") | null;
                q?: string;
                academic_year?: number | null;
                department?: number | null;
                club?: number | null;
                category?: number | null;
                faculty?: number | null;
                role?: ("in_charge" | "member") | null;
                missing?: ("any" | "circular" | "profile" | "attendance" | "report") | null;
                deleted?: boolean;
                sort?: "nearest" | "title" | "missing";
                page?: number;
                page_size?: number;
            };
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventList"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_event_api_events_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NewEvent"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventDetails"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    event_queue_api_events_queue_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Queue"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    read_event_api_events__event_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                event_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventDetails"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_event_api_events__event_id__delete: {
        parameters: {
            query: {
                version: number;
            };
            header?: never;
            path: {
                event_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    change_event_api_events__event_id__patch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                event_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Changes"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventDetails"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    approve_event_api_events__event_id__approve_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                event_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Approval"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventDetails"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    return_event_api_events__event_id__return_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                event_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Return"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventDetails"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    resubmit_event_api_events__event_id__resubmit_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                event_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Changes"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventDetails"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    restore_event_api_events__event_id__restore_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                event_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventDetails"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    set_team_api_events__event_id__team_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                event_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TeamChange"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventDetails"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    calendar_api_calendar_get: {
        parameters: {
            query: {
                from: string;
                to: string;
                scope?: "mine" | "department" | "all";
            };
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CalendarEvent"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    calendar_day_api_calendar__day__get: {
        parameters: {
            query?: {
                scope?: "mine" | "department" | "all";
            };
            header?: never;
            path: {
                day: string;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventOut"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_document_api_events__event_id__documents_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                event_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["Body_add_document_api_events__event_id__documents_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DocumentOut"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    read_document_api_documents__document_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                document_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DocumentOut"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    remove_document_api_documents__document_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                document_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    open_file_api_documents__document_id__file_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                document_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    read_text_api_documents__document_id__text_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                document_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DocumentText"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    correct_text_api_documents__document_id__text_patch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                document_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Correction"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PageOut"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    save_resource_persons_api_events__event_id__resource_persons_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                event_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ResourcePersons"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ResourcePersonOut"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    ai_status_api_ai_status_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AiStatus"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    set_ai_mode_api_ai_mode_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AiMode"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AiChoice"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    read_chat_api_chat_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Chat"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    clear_chat_api_chat_delete: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    attach_file_api_chat_files_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["Body_attach_file_api_chat_files_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StagedFileOut"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    send_message_api_chat_messages_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Question"];
            };
        };
        responses: {
            /** @description The answer */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    approve_proposal_api_proposals__proposal_id__approve_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                proposal_id: string;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["NewEvent"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventDetails"] | null;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    reject_proposal_api_proposals__proposal_id__reject_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                proposal_id: string;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_reports_api_reports_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportSummary"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_report_api_reports_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NewReport"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportOut"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    count_events_api_reports_count_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Conditions"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Count"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    read_report_api_reports__report_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                report_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportOut"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_report_api_reports__report_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                report_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    run_report_api_reports__report_id__run_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                report_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["Run"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportOut"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    save_report_api_reports__report_id__file_get: {
        parameters: {
            query: {
                format: "docx" | "xlsx";
            };
            header?: never;
            path: {
                report_id: number;
            };
            cookie?: {
                kiot_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
}
