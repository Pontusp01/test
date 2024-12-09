import os
from typing import List, Type

import xlsxwriter
from datetime import datetime
from datetime import timedelta
from dateutil.relativedelta import relativedelta
from core import ReportLayer
from tools import SergelExportRow, SergelRow, pad_value, PadConfLetter, CallPriceCalcType, clear_area_code, \
    ScheduleRow, AvailabilitySummary, ShiftPersonDates, WorkingShift, EventRec
from core import ConfigurationError
import logging


def CalculateAvailability(self, **kwargs):
    params = kwargs
    Availability_summary = AvailabilitySummary()
    params['userid'] = "'ADHE01'"
    params['from_date'] = '2024-03-06'
    # params['to_date'] = '2024-03-12'
    yearx = int(params['from_date'][0:4])
    monthx = int(params['from_date'][5:7])
    dayx = int(params['from_date'][8:10])
    from_date_x = datetime(yearx, monthx, dayx)
    if params.get('to_date') is not None:
        yearx = int(params['to_date'][0:4])
        monthx = int(params['to_date'][5:7])
        dayx = int(params['to_date'][8:10])
        curr_date = from_date_x
        last_date = datetime(yearx, monthx, dayx)
    else:
        curr_date = from_date_x
        last_date = from_date_x

    while curr_date <= last_date:
        Availability_summary.AddReportDate(curr_date)
        curr_date = curr_date + timedelta(days=1)

    # endDate = now + timedelta(days=-7) # (hours=-2)  # (days=-130, hours=-2)
    # ("%Y-%m-%d %H:%M:%S")
    end_date_x = curr_date + timedelta(days=1)
    params['start_date_time'] = from_date_x.strftime("%Y-%m-%d %H:%M:%S")  # "'2024-03-06 00:00:00.000'"
    params['end_date_time'] = end_date_x.strftime("%Y-%m-%d %H:%M:%S")  # "'2024-03-07 23:59:59.000'"

    try:
        try:
            SNAPS_conf = self.calculations[1]
            # "Calculations": "Name": "SNAPS","Class": "Availability"
            data = SNAPS_conf.generate_schedule_data(**params)
            schedule_rows: list[Type[ScheduleRow]] = []
            availability_rows = len(data)
            logging.info("Antal poster från View: [Sal_ShiftviewII] %s st", str(availability_rows))
            last_user_id = None
            if availability_rows > 0:
                for r in data:
                    try:
                        s_row = ScheduleRow()
                        s_row.xId = r[0]
                        s_row.DWgroup = r[1]
                        s_row.Firstname = r[2]
                        s_row.Lastname = r[3]
                        s_row.User_id = r[4]
                        s_row.Social_security_no = r[5]
                        s_row.Supervisor = r[6]
                        s_row.Orig_type = r[7]
                        s_row.Type = r[8]
                        s_row.Event = r[9]
                        s_row.Starttime = r[10]
                        s_row.Endtime = r[11]
                        s_row.Org = r[12]
                        s_row.Inserted = r[13]
                        s_row.Name = r[14]
                        s_row.Loneart = r[15]

                        if not Availability_summary.PersonExcist(s_row.User_id):
                            if len(Availability_summary.Shift_persons) > 0:
                                # calculate availability for previous user
                                Availability_summary.GetShiftPerson(last_user_id).CalcWorkShiftSchedule()

                            curr_person_dates = ShiftPersonDates(s_row.User_id)
                            Availability_summary.AddShiftPerson(curr_person_dates)
                            for report_d in Availability_summary.Report_dates:
                                new_work_shift = WorkingShift(s_row.User_id, report_d)
                                curr_person_dates.AddWorkingShift(new_work_shift)
                        else:
                            curr_person_dates = Availability_summary.GetShiftPerson(s_row.User_id)

                        last_user_id = s_row.User_id
                        curr_person_dates.AddScheduleRec(s_row)

                    except Exception as e:
                        logging.info(
                            "Schedule rec with xId: " + str(s_row.xID()) + " could not be imported!")
                        raise Exception("Schedule rec xId: " + str(s_row.xID()) + "could not be imported! Import "
                                                                                  "aborted", e.args)

                Availability_summary.GetShiftPerson(last_user_id).CalcWorkShiftSchedule()
            elif availability_rows == 0:
                # This will generate error
                raise Exception(
                    "SQL phrase select get no rows from View ([Sal_ShiftviewII])!")
        except Exception as e:
            raise Exception(e)

        for shift_date in Availability_summary.Shift_persons:
            for work_shift in shift_date.Working_shifts:
                if (len(work_shift.Shift_schedules) > 0):
                    logging.info("UserID:  " + shift_date.User_id + "  " + work_shift.Work_shift_date.strftime
                    ("%Y-%m-%d") + ",  " + str
                                 (len(
                                     work_shift.Shift_schedules)) + " schedule recs, start:  " + work_shift.Starttime.strftime
                                 ("%Y-%m-%d %H:%M:%S") + " end:  " + work_shift.Endtime.strftime("%Y-%m-%d %H:%M:%S"))
                else:
                    logging.info("UserID: " + shift_date.User_id + " " + work_shift.Work_shift_date.strftime(
                        "%Y-%m-%d") + ", " + str(len(work_shift.Shift_schedules)) + " schedule recs")
                for sched_rec in work_shift.Shift_schedules:
                    logging.info \
                        ("Schedule rec, T:  " + sched_rec.Type + " E:  " + sched_rec.Event + ", start: " + sched_rec.Starttime.strftime
                        ("%Y-%m-%d %H:%M:%S") + " end: " + sched_rec.Endtime.strftime("%Y-%m-%d %H:%M:%S"))

        CGINTERFACE_EXT_conf = self.calculations[0]
        # "Calculations": "Name": "CGINTERFACE_EXT","Class": "Availability"
        data = CGINTERFACE_EXT_conf.generate_data(**params)
        event_recs = len(data)
        alpha = 0
        for r in data:
            alpha += 1
            try:
                e_row = EventRec()
                e_row.User_id = r[0]
                e_row.Starttime = r[1]
                e_row.Endtime = r[2]
                e_row.Agent_status = r[3]
                e_row.Custom_worklevel_name = r[4]
                e_row.Ht = r[5]
                e_row.Rt = r[6]
                e_row.Cp = r[7]
                e_row.Datum = r[8]
                shift_person = Availability_summary.GetShiftPerson(e_row.User_id)
                if shift_person is not None:
                    shift_person.AddEventRec(e_row)
                # if alpha>100:
                #     break
            except Exception as e:
                logging.info(
                    "Event rec rec with User_id: " + s_row.User_id + " and Starttime: " + s_row.Starttime + " could not be imported!")
                raise Exception(
                    "Event rec rec with User_id: " + s_row.User_id + " and Starttime: " + s_row.Starttime + " could not be imported! Import aborted",
                    e.args)

        logging.info("Imported %s recs from base table: [cg_hist_agent_status]",
                     str(Availability_summary.Imported_event_recs))

        logging.info("Start process %s event recs to %s Schedule rows...",
                     str(Availability_summary.Imported_event_recs), str(Availability_summary.Calculated_schedule_recs))
        error_recs = 0
        exported_recs = 0

        for curr_person in Availability_summary.Shift_persons:
            for curr_shift in curr_person.Working_shifts:
                curr_shift.SummarizeEventRecs()

    except Exception as e:
        logging.critical(e)
        # logging.critical("Creating Sergel export file: " + full_file_name + " failed", exc_info=True)

    return Availability_summary
