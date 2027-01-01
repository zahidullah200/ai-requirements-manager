# ruff: noqa: E501
"""Demo designs, written by hand in the same format that the AI is asked for.

Each one matches the codes of the sample requirements in `sample_document.py`.
"""

COMMON_COMPONENTS = """\
## Components
Web app | client | Pages for every role, on desktop and mobile | API
API | service | Checks permissions and applies the rules | Database, File storage, Email service
Database | database | Keeps all records |
File storage | storage | Keeps uploaded files |
Email service | external | Sends password links and notifications |
"""

ACCOUNTS = """\
TABLE users | Everyone who can sign in
id | integer | pk
email | varchar | unique
password_hash | varchar |
full_name | varchar |
role | varchar |
language | varchar |
created_at | datetime |
TABLE notifications | Messages shown to a user
id | integer | pk
user_id | integer | fk users
message | text |
read_at | datetime | null
created_at | datetime |
"""

HISTORY = """\
TABLE audit_entries | Who changed what, and when
id | integer | pk
user_id | integer | fk users, null
table_name | varchar |
row_id | integer |
changes | json |
created_at | datetime |
"""

GENERIC = (
    """\
## Summary
The requirements describe a shared workspace. Staff create records, managers assign and follow \
them, and administrators control access. The record is the central table, and almost everything \
else belongs to a record or to a user.

## Actors
Staff | Creates and updates records
Manager | Assigns work and follows progress
Administrator | Controls accounts and roles

## Use cases
Register and sign in | Staff, Manager, Administrator | FR-01, FR-02, FR-13, FR-14, FR-27, FR-28
Change personal settings | Staff, Manager, Administrator | FR-12, FR-29, FR-30, FR-45
Manage records | Staff | FR-04, FR-08, FR-16, FR-18, FR-23, FR-31, FR-32, FR-33, FR-36
Search records | Staff, Manager | FR-05, FR-24, FR-34, FR-35
Assign a record | Manager | FR-06, FR-07, FR-19, FR-20, FR-21, FR-22, FR-37, FR-38, FR-39
Follow progress | Manager | FR-09, FR-10, FR-17, FR-25, FR-40, FR-41
Manage accounts and roles | Administrator | FR-03, FR-15, FR-26, FR-44
View the change history | Administrator | FR-11, FR-42, FR-43

"""
    + COMMON_COMPONENTS
    + """
## Main flow
Manager | Web app | Assigns a record to a member of staff
Web app | API | Sends the record and the person
API | API | Checks that the manager may assign it
API | Database | Saves the assignment and a history entry
API | Email service | Asks for a notification
Email service | Staff | Delivers the notification
API | Web app | Confirms the assignment

## Tables
"""
    + ACCOUNTS
    + """\
TABLE records | The main item that people work on
id | integer | pk
created_by_id | integer | fk users
assigned_to_id | integer | fk users, null
name | varchar |
description | text | null
status | varchar |
due_on | date | null
archived | boolean |
created_at | datetime |
TABLE attachments | Files added to a record
id | integer | pk
record_id | integer | fk records
uploaded_by_id | integer | fk users
file_name | varchar |
file_path | varchar | unique
created_at | datetime |
"""
    + HISTORY
)

SCHOOL = (
    """\
## Summary
The requirements describe a school office. Staff keep student records, managers plan classes and \
assign teachers, and administrators control access. Students join classes through enrolments, and \
attendance and grades belong to an enrolment.

## Actors
Teacher | Takes attendance and enters grades
Principal | Plans classes and follows results
Administrator | Controls accounts and roles

## Use cases
Register and sign in | Teacher, Principal, Administrator | FR-01, FR-02, FR-13, FR-14, FR-27, FR-28
Change personal settings | Teacher, Principal, Administrator | FR-12, FR-29, FR-30, FR-45
Manage student records | Teacher | FR-04, FR-08, FR-16, FR-18, FR-23, FR-31, FR-32, FR-33, FR-36
Search students and classes | Teacher, Principal | FR-05, FR-24, FR-34, FR-35
Assign a class to a teacher | Principal | FR-06, FR-07, FR-19, FR-20, FR-21, FR-22, FR-37, FR-38, FR-39
Follow attendance and grades | Principal | FR-09, FR-10, FR-17, FR-25, FR-40, FR-41
Manage accounts and roles | Administrator | FR-03, FR-15, FR-26, FR-44
View the change history | Administrator | FR-11, FR-42, FR-43

"""
    + COMMON_COMPONENTS
    + """
## Main flow
Teacher | Web app | Opens the class and marks attendance
Web app | API | Sends the attendance list
API | API | Checks that the teacher has this class
API | Database | Saves one row for each enrolment
API | Email service | Asks for a message about each absence
API | Web app | Confirms that attendance is saved

## Tables
"""
    + ACCOUNTS
    + """\
TABLE students | Children who attend the school
id | integer | pk
student_number | varchar | unique
full_name | varchar |
born_on | date |
guardian_name | varchar |
guardian_phone | varchar |
active | boolean |
TABLE subjects | What is taught
id | integer | pk
name | varchar | unique
TABLE classes | One subject taught by one teacher in a school year
id | integer | pk
subject_id | integer | fk subjects
teacher_id | integer | fk users, null
name | varchar |
school_year | varchar |
room | varchar | null
TABLE enrolments | A student in a class
id | integer | pk
student_id | integer | fk students
class_id | integer | fk classes
enrolled_on | date |
TABLE attendance | One lesson day for one enrolment
id | integer | pk
enrolment_id | integer | fk enrolments
lesson_date | date |
status | varchar |
TABLE grades | A result for one enrolment
id | integer | pk
enrolment_id | integer | fk enrolments
title | varchar |
score | decimal |
graded_on | date |
TABLE documents | Files added to a student record
id | integer | pk
student_id | integer | fk students
file_path | varchar | unique
created_at | datetime |
"""
    + HISTORY
)

LIBRARY = (
    """\
## Summary
The requirements describe a library. Librarians manage the catalogue and loans, managers follow \
the work, and administrators control access. A book can have several copies, and a loan always \
belongs to one copy and one member.

## Actors
Librarian | Manages the catalogue and loans
Manager | Follows loans and overdue books
Administrator | Controls accounts and roles

## Use cases
Register and sign in | Librarian, Manager, Administrator | FR-01, FR-02, FR-13, FR-14, FR-27, FR-28
Change personal settings | Librarian, Manager, Administrator | FR-12, FR-29, FR-30, FR-45
Manage books and loans | Librarian | FR-04, FR-08, FR-16, FR-18, FR-23, FR-31, FR-32, FR-33, FR-36
Search the catalogue | Librarian, Manager | FR-05, FR-24, FR-34, FR-35
Assign work to a librarian | Manager | FR-06, FR-07, FR-19, FR-20, FR-21, FR-22, FR-37, FR-38, FR-39
Follow overdue loans | Manager | FR-09, FR-10, FR-17, FR-25, FR-40, FR-41
Manage accounts and roles | Administrator | FR-03, FR-15, FR-26, FR-44
View the change history | Administrator | FR-11, FR-42, FR-43

"""
    + COMMON_COMPONENTS
    + """
## Main flow
Librarian | Web app | Scans the member card and the book
Web app | API | Asks to lend the copy
API | Database | Checks that the copy is free
API | API | Calculates the return date
API | Database | Saves the loan
API | Web app | Shows the return date

## Tables
"""
    + ACCOUNTS
    + """\
TABLE members | People who borrow books
id | integer | pk
card_number | varchar | unique
full_name | varchar |
email | varchar | unique
joined_on | date |
TABLE authors | People who wrote the books
id | integer | pk
name | varchar |
TABLE books | A title in the catalogue
id | integer | pk
isbn | varchar | unique
title | varchar |
published_year | integer | null
cover_path | varchar | null
TABLE book_authors | Links books to their authors
id | integer | pk
book_id | integer | fk books
author_id | integer | fk authors
TABLE copies | One physical copy of a book
id | integer | pk
book_id | integer | fk books
barcode | varchar | unique
status | varchar |
TABLE loans | A copy lent to a member
id | integer | pk
copy_id | integer | fk copies
member_id | integer | fk members
handled_by_id | integer | fk users, null
borrowed_on | date |
due_on | date |
returned_on | date | null
TABLE fines | Money owed for a late return
id | integer | pk
loan_id | integer | fk loans, unique
amount | decimal |
paid_at | datetime | null
"""
    + HISTORY
)

CLINIC = (
    """\
## Summary
The requirements describe a clinic. Receptionists keep patient records and book appointments, \
managers plan the work of doctors, and administrators control access. The appointment connects a \
patient with a doctor, and a visit note belongs to one appointment.

## Actors
Receptionist | Keeps patient records and books appointments
Clinic manager | Plans the work and follows appointments
Administrator | Controls accounts and roles

## Use cases
Register and sign in | Receptionist, Clinic manager, Administrator | FR-01, FR-02, FR-13, FR-14, FR-27, FR-28
Change personal settings | Receptionist, Clinic manager, Administrator | FR-12, FR-29, FR-30, FR-45
Manage patients and appointments | Receptionist | FR-04, FR-08, FR-16, FR-18, FR-23, FR-31, FR-32, FR-33, FR-36
Search appointments | Receptionist, Clinic manager | FR-05, FR-24, FR-34, FR-35
Assign an appointment to a doctor | Clinic manager | FR-06, FR-07, FR-19, FR-20, FR-21, FR-22, FR-37, FR-38, FR-39
Follow open appointments | Clinic manager | FR-09, FR-10, FR-17, FR-25, FR-40, FR-41
Manage accounts and roles | Administrator | FR-03, FR-15, FR-26, FR-44
View the change history | Administrator | FR-11, FR-42, FR-43

"""
    + COMMON_COMPONENTS
    + """
## Main flow
Receptionist | Web app | Chooses a patient, a doctor and a time
Web app | API | Asks to book the appointment
API | Database | Checks that the doctor is free
API | Database | Saves the appointment
API | Email service | Asks for a reminder to the patient
API | Web app | Confirms the appointment

## Tables
"""
    + ACCOUNTS
    + """\
TABLE patients | People who visit the clinic
id | integer | pk
full_name | varchar |
born_on | date |
phone | varchar |
email | varchar | null
TABLE doctors | Staff who see patients
id | integer | pk
user_id | integer | fk users, unique
speciality | varchar |
room | varchar | null
TABLE appointments | A planned visit
id | integer | pk
patient_id | integer | fk patients
doctor_id | integer | fk doctors
booked_by_id | integer | fk users, null
starts_at | datetime |
ends_at | datetime |
status | varchar |
TABLE visit_notes | What the doctor wrote about a visit
id | integer | pk
appointment_id | integer | fk appointments, unique
diagnosis | text |
treatment | text | null
created_at | datetime |
TABLE patient_files | Files added to a patient record
id | integer | pk
patient_id | integer | fk patients
file_path | varchar | unique
created_at | datetime |
"""
    + HISTORY
)

GYM = (
    """\
## Summary
The requirements describe a gym. Reception staff keep member records, managers plan classes and \
assign trainers, and administrators control access. A member has one membership at a time, which \
follows a plan, and joins classes through bookings.

## Actors
Receptionist | Keeps member records and bookings
Gym manager | Plans classes and follows payments
Administrator | Controls accounts and roles

## Use cases
Register and sign in | Receptionist, Gym manager, Administrator | FR-01, FR-02, FR-13, FR-14, FR-27, FR-28
Change personal settings | Receptionist, Gym manager, Administrator | FR-12, FR-29, FR-30, FR-45
Manage members and bookings | Receptionist | FR-04, FR-08, FR-16, FR-18, FR-23, FR-31, FR-32, FR-33, FR-36
Search members | Receptionist, Gym manager | FR-05, FR-24, FR-34, FR-35
Assign a class to a trainer | Gym manager | FR-06, FR-07, FR-19, FR-20, FR-21, FR-22, FR-37, FR-38, FR-39
Follow memberships and payments | Gym manager | FR-09, FR-10, FR-17, FR-25, FR-40, FR-41
Manage accounts and roles | Administrator | FR-03, FR-15, FR-26, FR-44
View the change history | Administrator | FR-11, FR-42, FR-43

"""
    + COMMON_COMPONENTS
    + """
## Main flow
Receptionist | Web app | Books a class for a member
Web app | API | Asks for a place in the class
API | Database | Checks the membership and the free places
API | Database | Saves the booking
API | Email service | Asks for a confirmation to the member
API | Web app | Confirms the booking

## Tables
"""
    + ACCOUNTS
    + """\
TABLE members | People who train at the gym
id | integer | pk
full_name | varchar |
email | varchar | unique
phone | varchar | null
photo_path | varchar | null
joined_on | date |
TABLE plans | A type of membership and its price
id | integer | pk
name | varchar | unique
monthly_price | decimal |
TABLE memberships | The plan of a member for a period
id | integer | pk
member_id | integer | fk members
plan_id | integer | fk plans
starts_on | date |
ends_on | date | null
TABLE payments | Money received for a membership
id | integer | pk
membership_id | integer | fk memberships
amount | decimal |
paid_at | datetime |
TABLE gym_classes | A group lesson at a fixed time
id | integer | pk
trainer_id | integer | fk users, null
name | varchar |
starts_at | datetime |
places | integer |
TABLE bookings | A place for a member in a class
id | integer | pk
member_id | integer | fk members
gym_class_id | integer | fk gym_classes
created_at | datetime |
"""
    + HISTORY
)

BY_KEYWORD = {
    "school": SCHOOL,
    "student": SCHOOL,
    "library": LIBRARY,
    "clinic": CLINIC,
    "hospital": CLINIC,
    "gym": GYM,
    "fitness": GYM,
}


def sample_design(name):
    """Return the sample whose subject appears in the project name."""
    words = name.lower()
    return next((text for keyword, text in BY_KEYWORD.items() if keyword in words), GENERIC)
