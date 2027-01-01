# ruff: noqa: E501
"""Demo content, written by hand in the same format that the AI is asked for."""

SAMPLE_DOCUMENT = """\
## 1. Introduction
{name} gives its users one place to manage their daily records, tasks and reports. \
This document describes what the first release must do and how well it must do it.

## 2. Overall Description
The product is a web application for staff, managers and administrators. Each role sees only the \
information it needs, and the application works on both desktop and mobile browsers.

## 3. Functional Requirements
FR-01 | Users can register with an email address and sign in with a password. | High | -
FR-02 | Users can reset a forgotten password through an emailed link. | High | FR-01
FR-03 | Administrators can assign a role to each user account. | High | FR-01
FR-04 | Staff can create, view, edit and archive records. | High | FR-03
FR-05 | Users can search records by name, date and status. | High | FR-04
FR-06 | Managers can assign a record to a member of staff. | Medium | FR-04
FR-07 | Users receive a notification when a record is assigned to them. | Medium | FR-06
FR-08 | Users can attach PDF and image files to a record. | Medium | FR-04
FR-09 | Managers can view a dashboard of open, overdue and completed work. | Medium | FR-06
FR-10 | Managers can export a filtered list of records as a CSV file. | Low | FR-05
FR-11 | Administrators can view a history of changes to each record. | Medium | FR-04
FR-12 | Users can choose the language of the interface. | Low | -
FR-13 | The system locks an account for 15 minutes after 5 failed sign-in attempts. | High | FR-01
FR-14 | Users can change their own password after entering the current one. | High | FR-01
FR-15 | Administrators can deactivate an account without deleting its records. | High | FR-03
FR-16 | The system refuses to save a record while a required field is empty. | High | FR-04
FR-17 | Managers can restore an archived record. | Medium | FR-04
FR-18 | The system warns staff when a new record has the same name as an existing one. | Medium | FR-04
FR-19 | Managers can set a due date on an assigned record. | High | FR-06
FR-20 | Staff receive a reminder one day before an assigned record is due. | Medium | FR-19
FR-21 | Staff can mark an assigned record as completed. | High | FR-06
FR-22 | Managers can move an assigned record to another member of staff. | Medium | FR-06
FR-23 | Staff can add comments to a record. | Medium | FR-04
FR-24 | Users can sort search results by name, date or status. | Medium | FR-05
FR-25 | Managers can view a monthly report of completed records for each member of staff. | Medium | FR-21
FR-26 | Administrators can invite a new user by email. | Medium | FR-03
FR-27 | Users can sign out of all their devices at once. | Medium | FR-01
FR-28 | Users can edit their name, phone number and photo. | Low | FR-01
FR-29 | Users can choose which notifications they receive by email. | Low | FR-07
FR-30 | Users can mark a notification as read. | Low | FR-07
FR-31 | Staff can import records from a CSV file. | Medium | FR-16
FR-32 | The system lists every row of an imported file that it could not save. | Medium | FR-31
FR-33 | Staff can group records into categories. | Medium | FR-04
FR-34 | Users can filter search results by category. | Medium | FR-33
FR-35 | Users can save a search and run it again later. | Low | FR-05
FR-36 | Staff can print a record with its comments. | Low | FR-23
FR-37 | Managers can assign several records in one step. | Medium | FR-06
FR-38 | Staff can view a calendar of their assigned records by due date. | Medium | FR-19
FR-39 | Managers can set an assigned record to repeat every week or month. | Low | FR-19
FR-40 | Managers can compare the completed records of two months. | Low | FR-25
FR-41 | Managers can download the monthly report as a PDF file. | Medium | FR-25
FR-42 | Administrators can filter the history of changes by user and date. | Medium | FR-11
FR-43 | Administrators can restore the previous values of a changed record. | Low | FR-11
FR-44 | Administrators can edit the list of record statuses. | Medium | FR-03
FR-45 | Users can set the time zone used for dates and reminders. | Low | FR-12

## 4. Non-Functional Requirements
NFR-01 | 95% of pages load within 2 seconds with 200 users signed in. | High
NFR-02 | All traffic between the browser and the server uses HTTPS. | High
NFR-03 | Passwords are stored only as salted hashes. | High
NFR-04 | The service is available 99.5% of the time each month. | Medium
NFR-05 | The database is backed up daily and can be restored within 4 hours. | High
NFR-06 | The interface meets the WCAG 2.2 AA accessibility guidelines. | Medium
NFR-07 | The interface works on screens from 360 pixels wide. | Medium
NFR-08 | Automated tests cover at least 80% of the server code. | Low
NFR-09 | A search over 100,000 records returns its first page within 1 second. | High
NFR-10 | The server checks the role of the user on every request. | High
NFR-11 | A session ends after 30 minutes without activity. | Medium
NFR-12 | Uploaded files are limited to 10 MB each. | Medium
NFR-13 | The interface works in the two latest versions of Chrome, Edge, Firefox and Safari. | Medium
NFR-14 | Every error message tells the user what to do next. | Medium
NFR-15 | The history of changes is kept for at least 2 years. | Medium
NFR-16 | Backups are encrypted and stored in a second location. | High
NFR-17 | A new server can be installed from the written instructions within 1 hour. | Low
NFR-18 | The system sends an alert to administrators within 5 minutes of an outage. | Medium
NFR-19 | Personal data is deleted within 30 days of an approved request. | High
NFR-20 | All interface text is stored in translation files. | Low
"""
