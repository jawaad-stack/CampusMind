% =============================================================================
% CampusMind - University Knowledge Base (SWI-Prolog)
% Modules 5 & 6 + First-Order Logic Demonstration
% =============================================================================

% --- 1. Students ---
student(jawad).
student(ayesha).
student(ali).
student(zainab).

% student_info(Student, RegNo, Department, CurrentSemester).
student_info(jawad, 'SP25-BSE-022', software_engineering, 4).
student_info(ayesha, 'SP25-BCS-014', computer_science, 4).
student_info(ali, 'FA24-BCS-031', computer_science, 5).
student_info(zainab, 'SP26-BSE-008', software_engineering, 2).

% --- 2. Departments ---
department(computer_science).
department(software_engineering).
department(electrical_engineering).

% --- 3. Courses ---
course(programming_fundamentals).
course(object_oriented_programming).
course(discrete_structures).
course(data_structures).
course(database_systems).
course(software_engineering_core).
course(computer_networks).
course(artificial_intelligence).
course(machine_learning).
course(digital_logic_design).

% course_department(Course, Department).
course_department(programming_fundamentals, computer_science).
course_department(object_oriented_programming, computer_science).
course_department(discrete_structures, computer_science).
course_department(data_structures, computer_science).
course_department(database_systems, computer_science).
course_department(computer_networks, computer_science).
course_department(artificial_intelligence, computer_science).
course_department(machine_learning, computer_science).
course_department(software_engineering_core, software_engineering).
course_department(digital_logic_design, electrical_engineering).

% course_semester(Course, RecommendedSemester).
course_semester(programming_fundamentals, 1).
course_semester(digital_logic_design, 1).
course_semester(object_oriented_programming, 2).
course_semester(discrete_structures, 2).
course_semester(data_structures, 3).
course_semester(database_systems, 4).
course_semester(software_engineering_core, 4).
course_semester(computer_networks, 4).
course_semester(artificial_intelligence, 4).
course_semester(machine_learning, 6).

% --- 4. Instructors & Teaching Assignments ---
instructor(dr_ayesha_khan).
instructor(prof_bilal_ahmed).
instructor(dr_sana_tariq).
instructor(engr_usman_malik).
instructor(dr_kamran_siddiqui).
instructor(dr_hamza_raza).

% teaches(Instructor, Course).
teaches(dr_ayesha_khan, artificial_intelligence).
teaches(dr_ayesha_khan, machine_learning).
teaches(prof_bilal_ahmed, data_structures).
teaches(prof_bilal_ahmed, programming_fundamentals).
teaches(dr_sana_tariq, database_systems).
teaches(engr_usman_malik, software_engineering_core).
teaches(dr_kamran_siddiqui, computer_networks).
teaches(dr_hamza_raza, object_oriented_programming).
teaches(dr_hamza_raza, discrete_structures).

% --- 5. Course Prerequisites ---
% prerequisite(Course, RequiredPrerequisite).
prerequisite(object_oriented_programming, programming_fundamentals).
prerequisite(data_structures, object_oriented_programming).
prerequisite(database_systems, data_structures).
prerequisite(software_engineering_core, object_oriented_programming).
prerequisite(computer_networks, data_structures).
prerequisite(artificial_intelligence, data_structures).
prerequisite(artificial_intelligence, discrete_structures).
prerequisite(machine_learning, artificial_intelligence).

% --- 6. Completed Courses ---
% completed(Student, Course).
completed(jawad, programming_fundamentals).
completed(jawad, object_oriented_programming).
completed(jawad, discrete_structures).
completed(jawad, data_structures).

completed(ayesha, programming_fundamentals).
completed(ayesha, object_oriented_programming).
completed(ayesha, discrete_structures).
completed(ayesha, data_structures).
completed(ayesha, artificial_intelligence).

completed(ali, programming_fundamentals).
completed(ali, object_oriented_programming).

completed(zainab, programming_fundamentals).

% --- 7. Current Enrollments ---
% enrolled(Student, Course).
enrolled(jawad, artificial_intelligence).
enrolled(jawad, database_systems).
enrolled(jawad, software_engineering_core).
enrolled(jawad, computer_networks).

enrolled(ayesha, database_systems).
enrolled(ayesha, machine_learning).

enrolled(ali, data_structures).
enrolled(zainab, object_oriented_programming).

% --- 8. Assignments & Attendance Facts ---
% assignment_for(AssignmentTitle, Course).
assignment_for(search_algorithms_assignment, artificial_intelligence).
assignment_for(bst_assignment, data_structures).
assignment_for(sql_normalization_task, database_systems).
assignment_for(srs_document_draft, software_engineering_core).
assignment_for(subnetting_worksheet, computer_networks).

% attendance_pct(Student, Course, Percentage).
attendance_pct(jawad, artificial_intelligence, 92).
attendance_pct(jawad, database_systems, 86).
attendance_pct(jawad, software_engineering_core, 90).
attendance_pct(jawad, computer_networks, 70).

% =============================================================================
% RULES (Conjunction, Disjunction, Recursion, Unification, Modus Ponens)
% =============================================================================

% Rule 1: Course belongs to a department (direct query helper).
offered_by(Department, Course) :-
    department(Department),
    course_department(Course, Department).

% Rule 2: Student-Instructor relationship (Conjunction / AND).
student_instructor(Student, Instructor, Course) :-
    enrolled(Student, Course),
    teaches(Instructor, Course).

% Rule 3: Recursive prerequisite chain (Base case + Recursive case).
depends_on(Course, AncestorPrereq) :-
    prerequisite(Course, AncestorPrereq).
depends_on(Course, AncestorPrereq) :-
    prerequisite(Course, DirectPrereq),
    depends_on(DirectPrereq, AncestorPrereq).

% Rule 4: Missing prerequisite detection.
missing_prerequisite(Student, Course, Prereq) :-
    prerequisite(Course, Prereq),
    \+ completed(Student, Prereq).

% Rule 5: Course eligibility (Conjunction + Negation-as-failure).
% A student is eligible if the course is not yet completed and no prerequisite is missing.
eligible_for(Student, Course) :-
    student(Student),
    course(Course),
    \+ completed(Student, Course),
    \+ missing_prerequisite(Student, Course, _).

% Rule 6: Semester eligibility (Conjunction AND + Disjunction OR).
% Eligible for current semester or next immediate semester.
eligible_for_semester(Student, TargetSemester) :-
    student_info(Student, _, _, CurrentSemester),
    NextSemester is CurrentSemester + 1,
    (TargetSemester =:= CurrentSemester ; TargetSemester =:= NextSemester).

% Rule 7: First-Order Logic relationship (Disjunction OR).
% Every student enrolled in OR having completed a course has an academic relationship with it.
academic_relationship(Student, Course) :-
    enrolled(Student, Course) ;
    completed(Student, Course).

% Rule 8: Combined advisory rule (Disjunction OR + Conjunction AND).
needs_academic_attention(Student, Course) :-
    (attendance_pct(Student, Course, Pct), Pct < 75) ;
    missing_prerequisite(Student, Course, _).

% =============================================================================
% LAB 13 & LAB 14 EXTENSIONS (Multi-hop Relations, Arithmetic, format/2, Advisor)
% =============================================================================

% --- Course credit hours (facts for arithmetic rules) ---
course_credits(programming_fundamentals, 4).
course_credits(object_oriented_programming, 4).
course_credits(discrete_structures, 3).
course_credits(data_structures, 4).
course_credits(database_systems, 4).
course_credits(software_engineering_core, 3).
course_credits(computer_networks, 3).
course_credits(artificial_intelligence, 3).
course_credits(machine_learning, 3).
course_credits(digital_logic_design, 4).

% Rule 9 (Lab 13 multi-hop relation): Two distinct students enrolled in the same course.
classmate(Student1, Student2, Course) :-
    enrolled(Student1, Course),
    enrolled(Student2, Course),
    Student1 \= Student2.

% Rule 10 (Lab 13 multi-hop relation): Two distinct students sharing the same instructor.
shared_instructor(Student1, Student2, Instructor) :-
    student_instructor(Student1, Instructor, _),
    student_instructor(Student2, Instructor, _),
    Student1 \= Student2.

% Rule 11 (Lab 13 constant + variable clauses with arithmetic `is`, analogous to whatGrade/1):
semester_standing(1, 'Freshman - Semester 1').
semester_standing(2, 'Freshman - Semester 2').
semester_standing(Other, Status) :-
    integer(Other),
    Other > 2,
    Remaining is 8 - Other,
    format(atom(Status), 'Upperclassman (~w semester(s) remaining)', [Remaining]).

% Rule 12 (Lab 13 recursive arithmetic over a list of courses, analogous to equivalent resistance):
total_credits_list([], 0).
total_credits_list([Course|Rest], TotalCredits) :-
    course_credits(Course, Credits),
    total_credits_list(Rest, RestTotal),
    TotalCredits is Credits + RestTotal.

% Rule 13 (Lab 13 write/1 & format/2 formatted explanation inside a KB rule):
describe_enrollment(Student, Course) :-
    enrolled(Student, Course),
    teaches(Instructor, Course),
    course_credits(Course, Credits),
    format('~w is enrolled in ~w (~w cr.) taught by ~w.~n', [Student, Course, Credits, Instructor]).

% Rule 14 (Lab 14 Prolog Expert Advisor, analogous to tourist checkpackage(Day, Cost)):
study_package_advice(DaysAvailable, HoursPerDay, crash_review) :-
    DaysAvailable > 0, DaysAvailable < 4, HoursPerDay >= 2, !.
study_package_advice(DaysAvailable, HoursPerDay, balanced_plan) :-
    DaysAvailable >= 4, DaysAvailable =< 7, HoursPerDay >= 2, !.
study_package_advice(DaysAvailable, HoursPerDay, intensive_mastery) :-
    DaysAvailable > 7, HoursPerDay >= 3, !.
study_package_advice(_, _, light_revision).
