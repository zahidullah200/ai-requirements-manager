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

## 4. Non-Functional Requirements
NFR-01 | 95% of pages load within 2 seconds with 200 users signed in. | High
NFR-02 | All traffic between the browser and the server uses HTTPS. | High
NFR-03 | Passwords are stored only as salted hashes. | High
NFR-04 | The service is available 99.5% of the time each month. | Medium
NFR-05 | The database is backed up daily and can be restored within 4 hours. | High
NFR-06 | The interface meets the WCAG 2.2 AA accessibility guidelines. | Medium
NFR-07 | The interface works on screens from 360 pixels wide. | Medium
NFR-08 | Automated tests cover at least 80% of the server code. | Low
"""
