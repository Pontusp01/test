import os
from typing import Type
import mysql.connector
import pyodbc
import pprint
import logging
from logging.handlers import TimedRotatingFileHandler
import json
from datetime import date, datetime, timedelta
from dateutil.relativedelta import relativedelta

from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from urllib.parse import urlparse
from urllib.parse import parse_qs

from enum import Enum


class PadConfLetter(Enum):
    FROM_BEGIN = 0
    FROM_END = 1


class CallPriceCalcType(Enum):
    MANUAL = 0
    FIXED = 1
    START = 2
    MIN = 3
    MAX = 4
    TIME = 5
    DIFF_TARIFF = 6
    PRESYSTEM = 7


def clear_area_code(phone_no):
    s1 = None
    if phone_no is not None:
        if str(phone_no).startswith("0046"):
            s1 = "0" + phone_no[4:]
        elif str(phone_no).startswith("+46"):
            s1 = "0" + phone_no[3:]
        elif str(phone_no).startswith("46"):
            s1 = "0" + phone_no[2:]
        elif str(phone_no).startswith("+"):
            s1 = "00" + phone_no[1:]
        else:
            s1 = phone_no
    return s1


class SergelRow:

    def __init__(self, imp_b_no):
        self._xId = None
        self._yId = None
        self._call_tag = None
        self._row_id = None
        self._charged_part = None
        self._call_date = None
        self._call_start_time = None
        self._create_time = None
        self._contact_established_time = None
        self._call_duration = None
        self._call_duration_long = None
        self._duration_diff = None
        self._entrance_escpoint = None
        self._contact_source_type = None
        self._release_type = None
        self._errand_id = None
        self._feedback = None
        self._target_domain = None
        self._close_time = None
        self._tariff_class = None
        self._a_no = None
        self._b_no_orig = imp_b_no
        self._b_no = imp_b_no
        match imp_b_no:
            case '118888':
                self._b_no_tariff_class = '118118'
            case '118999':
                self._b_no_tariff_class = '118118'
            case '118116':
                self._b_no_tariff_class = '118118'
            case '118101':
                self._b_no_tariff_class = '118100'
            case '118117':
                self._b_no_tariff_class = '118229'
            case default:
                self._b_no_tariff_class = imp_b_no

        self._c_no = None
        self._operator_name = None
        self._man_price = 0  # [0]
        self._fixed_price = 0  # [1]
        self._start_price = 0  # [2]
        self._min_price = 0  # [3]
        self._max_price = 0  # [4]
        self._time_price = 0  # [5]
        self._diff_tariff = 0  # [6]
        self._presystem_price = 0  # [7]
        self._netwIdAnoTelenor = None
        self._netwIdBnoTelenor = None
        self._netwIdBno = None
        self._netwIdAno = None
        self._opIdA = None
        self._opIdB = None

    def Clone(self):
        newRow = SergelRow(self.B_no)
        newRow.set_xId(self.get_xId())
        newRow.yId = self.yId
        newRow.set_call_tag(self.get_call_tag())
        newRow.set_row_id(self.get_row_id())
        newRow.set_charged_part(self.get_charged_part())
        newRow.set_call_date(self.get_call_date())
        newRow.Call_start_time = self.Call_start_time
        newRow.Create_time = self.Create_time
        newRow.Contact_established_time = self.Contact_established_time
        newRow.Call_duration = self.Call_duration
        newRow.Call_duration_long = self.Call_duration_long
        newRow.Duration_diff = self.Duration_diff
        newRow.Entrance_escpoint = self.Entrance_escpoint
        newRow.Contact_source_type = self.Contact_source_type
        newRow.Release_type = self.Release_type
        newRow.Errand_id = self.Errand_id
        newRow.Feedback = self.Feedback
        newRow.Target_domain = self.Target_domain
        newRow.Close_time = self.Close_time
        newRow.Tariff_class = self.Tariff_class
        newRow.A_no = self.A_no
        # self._b_no_orig = imp_b_no
        # self._b_no = imp_b_no
        # self._b_no_tariff_class =
        newRow.C_no = self.C_no
        newRow.Operator_name = self.Operator_name
        newRow.Man_price = self.Man_price  # [0]
        newRow.Fixed_price = self.Fixed_price  # [1]
        newRow.Start_price = self.Start_price  # [2]
        newRow.Min_price = self.Min_price  # [3]
        newRow.Max_price = self.Max_price  # [4]
        newRow.Time_price = self.Time_price  # [5]
        newRow.Diff_tariff = self.Diff_tariff  # [6]
        newRow.Presystem_price = self.Presystem_price  # [7]
        newRow.NetwIdAnoTelenor = self.NetwIdAnoTelenor
        newRow.NetwIdBnoTelenor = self.NetwIdBnoTelenor
        newRow.NetwIdBno = self.NetwIdBno
        newRow.NetwIdAno = self.NetwIdAno
        newRow.OpIdA = self.OpIdA
        newRow.OpIdB = self.OpIdB
        return newRow

    def get_xId(self):
        return self._xId

    def set_xId(self, value):
        self._xId = value

    @property
    def yId(self):
        return self._yId

    @yId.setter
    def yId(self, value):
        self._yId = value

    def get_call_tag(self):
        return self._call_tag

    def set_call_tag(self, value):
        self._call_tag = value

    def get_row_id(self):
        return self._row_id

    def set_row_id(self, value):
        self._row_id = value

    def get_charged_part(self):
        return self._charged_part

    def set_charged_part(self, value):
        self._charged_part = value

    def get_call_date(self):
        return self._call_date

    def set_call_date(self, value):
        self._call_date = value

    @property
    def Call_start_time(self):
        return self._call_start_time

    @Call_start_time.setter
    def Call_start_time(self, value):
        self._call_start_time = value

    @property
    def Create_time(self):
        return self._create_time

    @Create_time.setter
    def Create_time(self, value):
        self._create_time = value

    @property
    def Contact_established_time(self):
        return self._contact_established_time

    @Contact_established_time.setter
    def Contact_established_time(self, value):
        self._contact_established_time = value

    @property
    def Close_time(self):
        return self._close_time

    @Close_time.setter
    def Close_time(self, value):
        self._close_time = value

    @property
    def Call_duration(self):
        return self._call_duration

    @Call_duration.setter
    def Call_duration(self, value):
        self._call_duration = value

    @property
    def Call_duration_long(self):
        return self._call_duration_long

    @Call_duration_long.setter
    def Call_duration_long(self, value):
        self._call_duration_long = value

    @property
    def Duration_diff(self):
        return self._duration_diff

    @Duration_diff.setter
    def Duration_diff(self, value):
        self._duration_diff = value

    @property
    def Entrance_escpoint(self):
        return self._entrance_escpoint

    @Entrance_escpoint.setter
    def Entrance_escpoint(self, value):
        self._entrance_escpoint = value

    @property
    def Contact_source_type(self):
        return self._contact_source_type

    @Contact_source_type.setter
    def Contact_source_type(self, value):
        self._contact_source_type = value

    @property
    def Release_type(self):
        return self._release_type

    @Release_type.setter
    def Release_type(self, value):
        self._release_type = value

    @property
    def Errand_id(self):
        return self._errand_id

    @Errand_id.setter
    def Errand_id(self, value):
        self._errand_id = value

    @property
    def Feedback(self):
        return self._feedback

    @Feedback.setter
    def Feedback(self, value):
        self._feedback = value

    @property
    def Target_domain(self):
        return self._target_domain

    @Target_domain.setter
    def Target_domain(self, value):
        self._target_domain = value

    @property
    def A_no(self):
        return self._a_no

    @A_no.setter
    def A_no(self, value):
        self._a_no = value

    @property
    def B_no_orig(self):
        return self._b_no_orig

    @property
    def B_no_tariff_class(self):
        return self._b_no_tariff_class

    @property
    def B_no(self):
        return self._b_no

    @B_no.setter
    def B_no(self, value):
        self._b_no = value

    @property
    def C_no(self):
        return self._c_no

    @C_no.setter
    def C_no(self, value):
        # if value is None:
        #    value = ""
        self._c_no = value

    @property
    def Operator_name(self):
        return self._operator_name

    @Operator_name.setter
    def Operator_name(self, value):
        self._operator_name = value

    @property
    def Tariff_class(self):
        return self._tariff_class

    @Tariff_class.setter
    def Tariff_class(self, value):
        self._tariff_class = value

    @property
    def OpIdA(self):
        return self._opIdA

    @OpIdA.setter
    def OpIdA(self, value):
        self._opIdA = value

    @property
    def OpIdB(self):
        return self._opIdB

    @OpIdB.setter
    def OpIdB(self, value):
        self._opIdB = value

    @property
    def NetwIdAno(self):
        return self._netwIdAno

    @NetwIdAno.setter
    def NetwIdAno(self, value):
        self._netwIdAno = value

    @property
    def NetwIdBno(self):
        return self._netwIdBno

    @NetwIdBno.setter
    def NetwIdBno(self, value):
        self._netwIdBno = value

    @property
    def NetwIdAnoTelenor(self):
        return self._netwIdAnoTelenor

    @NetwIdAnoTelenor.setter
    def NetwIdAnoTelenor(self, value):
        self._netwIdAnoTelenor = value

    @property
    def NetwIdBnoTelenor(self):
        return self._netwIdBnoTelenor

    @NetwIdBnoTelenor.setter
    def NetwIdBnoTelenor(self, value):
        self._netwIdBnoTelenor = value

    @property
    def Man_price(self):
        return self._man_price

    @Man_price.setter
    def Man_price(self, value):
        self._man_price = value

    @property
    def Fixed_price(self):
        return self._fixed_price

    @Fixed_price.setter
    def Fixed_price(self, value):
        self._fixed_price = value

    @property
    def Start_price(self):
        return self._start_price

    @Start_price.setter
    def Start_price(self, value):
        self._start_price = value

    @property
    def Min_price(self):
        return self._min_price

    @Min_price.setter
    def Min_price(self, value):
        self._min_price = value

    @property
    def Max_price(self):
        return self._max_price

    @Max_price.setter
    def Max_price(self, value):
        self._max_price = value

    @property
    def Time_price(self):
        return self._time_price

    @Time_price.setter
    def Time_price(self, value):
        self._time_price = value

    @property
    def Diff_tariff(self):
        return self._diff_tariff

    @Diff_tariff.setter
    def Diff_tariff(self, value):
        self._diff_tariff = value

    @property
    def Presystem_price(self):
        return self._presystem_price

    @Presystem_price.setter
    def Presystem_price(self, value):
        self._presystem_price = value

    @property
    def Operator_name_exp(self):
        if self.Operator_name is None:
            self.Operator_name = "made01"
        elif str(self.Operator_name).upper().startswith("telia".upper()):
            self.Operator_name = "telia"
        self.Operator_name = self.Operator_name.replace("[", "")
        self.Operator_name = self.Operator_name.replace("[", "")
        self.Operator_name = self.Operator_name.replace("_", "")
        s1 = self.Operator_name
        if len(self.Operator_name) < 6:
            s1 = pad_value(self.Operator_name, " ", PadConfLetter.FROM_BEGIN, 6)
        elif len(self.Operator_name) > 6:
            s1 = self.Operator_name[0:6]
        return s1


class SergelExportRow:

    def __init__(self):
        self._xId = None
        self._xCreated = None
        self._xModified = None
        self._last_file_seqNr = None
        self._last_rec_seqNr = None
        self._last_row_id = None
        self._exported_recs = None
        self._selected_recs = None
        self._a_no_is_null = None
        self._added_settle_no = None

    @property
    def xId(self):
        return self._xId

    @xId.setter
    def xId(self, value):
        self._xId = value

    @property
    def xCreated(self):
        return self._xCreated

    @xCreated.setter
    def xCreated(self, value):
        self._xCreated = value

    @property
    def xModified(self):
        return self._xModified

    @xModified.setter
    def xModified(self, value):
        self._xModified = value

    @property
    def Last_exp_file_seqNr(self):
        return self._last_file_seqNr

    @Last_exp_file_seqNr.setter
    def Last_exp_file_seqNr(self, value):
        self._last_file_seqNr = value

    @property
    def Last_exp_rec_seqNr(self):
        return self._last_rec_seqNr

    @Last_exp_rec_seqNr.setter
    def Last_exp_rec_seqNr(self, value):
        self._last_rec_seqNr = value

    @property
    def Last_row_id(self):
        return self._last_row_id

    @Last_row_id.setter
    def Last_row_id(self, value):
        self._last_row_id = value

    @property
    def Selected_recs(self):
        return self._selected_recs

    @Selected_recs.setter
    def Selected_recs(self, value):
        self._selected_recs = value

    @property
    def Imported_recs(self):
        return self._imported_recs

    @Imported_recs.setter
    def Imported_recs(self, value):
        self._imported_recs = value

    @property
    def Exported_recs(self):
        return self._exported_recs

    @Exported_recs.setter
    def Exported_recs(self, value):
        self._exported_recs = value

    @property
    def Error_recs(self):
        return self._error_recs

    @Error_recs.setter
    def Error_recs(self, value):
        self._error_recs = value

    @property
    def A_no_is_null(self):
        return self._a_no_is_null

    @A_no_is_null.setter
    def A_no_is_null(self, value):
        self._a_no_is_null = value

    @property
    def Added_settle_no(self):
        return self._added_settle_no

    @Added_settle_no.setter
    def Added_settle_no(self, value):
        self._added_settle_no = value


def pad_value(original, pad_symbol, pad_from, width_str):
    if original is None:
        original = ""
    new_str = original

    if len(original) < width_str:
        if pad_from == PadConfLetter.FROM_BEGIN:  # 'Hi' -> '     Hi' 123 -> '00000123'
            new_str = '{message:{fill}{align}{width}}'.format(message=original, fill=pad_symbol, align='>',
                                                              width=width_str, )
        elif pad_from == PadConfLetter.FROM_END:  # 'Hi     '
            new_str = '{message:{fill}{align}{width}}'.format(message=original, fill=pad_symbol, align='<',
                                                              width=width_str, )

    return new_str


class ScheduleRow:

    def __init__(self):
        self._xId = None
        self._DWgroup = None
        self._user_id = None
        self._firstname = None
        self._lastname = None
        self._social_security_no = None
        self._supervisor = None
        self._orig_type = None
        self._type = None
        self._event = None
        self._starttime = None
        self._endtime = None
        self._org = None
        self._inserted = None
        self._name = None
        self._loneart = None

    @property
    def StarttimePeriod(self):
        return self.Starttime.strftime("%Y-%m-%d %H:%M:%S") if self.Starttime else ""

    @property
    def EndtimePeriod(self):
        return self.Endtime.strftime("%Y-%m-%d %H:%M:%S") if self.Endtime else ""
        
    @property
    def xId(self):
        return self._xId

    @xId.setter
    def xId(self, value):
        self._xId = value

    @property
    def DWgroup(self):
        return self._DWgroup

    @DWgroup.setter
    def DWgroup(self, value):
        self._DWgroup = value

    @property
    def User_id(self):
        return self._user_id

    @User_id.setter
    def User_id(self, value):
        self._user_id = value

    @property
    def Firstname(self):
        return self._firstname

    @Firstname.setter
    def Firstname(self, value):
        self._firstname = value

    @property
    def Lastname(self):
        return self._lastname

    @Lastname.setter
    def Lastname(self, value):
        self._lastname = value

    @property
    def Social_security_no(self):
        return self._social_security_no

    @Social_security_no.setter
    def Social_security_no(self, value):
        self._social_security_no = value

    @property
    def Supervisor(self):
        return self._supervisor

    @Supervisor.setter
    def Supervisor(self, value):
        self._supervisor = value

    @property
    def Orig_type(self):
        return self._orig_type

    @Orig_type.setter
    def Orig_type(self, value):
        self._orig_type = value

    @property
    def Type(self):
        return self._type

    @Type.setter
    def Type(self, value):
        self._type = value

    @property
    def Event(self):
        return self._event

    @Event.setter
    def Event(self, value):
        self._event = value

    @property
    def Starttime(self):
        return self._starttime

    @Starttime.setter
    def Starttime(self, value):
        self._starttime = value

    @property
    def Endtime(self):
        return self._endtime

    @Endtime.setter
    def Endtime(self, value):
        self._endtime = value

    @property
    def Org(self):
        return self._org

    @Org.setter
    def Org(self, value):
        self._org = value

    @property
    def Inserted(self):
        return self._inserted

    @Inserted.setter
    def Inserted(self, value):
        self._inserted = value

    @property
    def Name(self):
        return self._name

    @Name.setter
    def Name(self, value):
        self._name = value

    @property
    def Loneart(self):
        return self._loneart

    @Loneart.setter
    def Loneart(self, value):
        self._loneart = value


class EventRec:

    def __init__(self):
        self._xId = None
        self._user_id = None
        self._starttime = None
        self._endtime = None
        self._agent_status = None
        self._custom_worklevel_name = None
        self._ht = None
        self._rt = None
        self._cp = None
        self._datum = None

    @property
    def StarttimePeriod(self):
        return self.Starttime.strftime("%Y-%m-%d %H:%M:%S") if self.Starttime else ""

    @property
    def EndtimePeriod(self):
        return self.Endtime.strftime("%Y-%m-%d %H:%M:%S") if self.Endtime else ""

    @property
    def xId(self):
        return self._xId

    @xId.setter
    def xId(self, value):
        self._xId = value

    @property
    def User_id(self):
        return self._user_id

    @User_id.setter
    def User_id(self, value):
        self._user_id = value

    @property
    def Starttime(self):
        return self._starttime

    @Starttime.setter
    def Starttime(self, value):
        self._starttime = value

    @property
    def Endtime(self):
        return self._endtime

    @Endtime.setter
    def Endtime(self, value):
        self._endtime = value

    @property
    def Agent_status(self):
        return self._agent_status

    @Agent_status.setter
    def Agent_status(self, value):
        self._agent_status = value

    @property
    def Custom_worklevel_name(self):
        return self._custom_worklevel_name

    @Custom_worklevel_name.setter
    def Custom_worklevel_name(self, value):
        self._custom_worklevel_name = value

    @property
    def Ht(self):
        return self._ht

    @Ht.setter
    def Ht(self, value):
        self._ht = value

    @property
    def Rt(self):
        return self._rt

    @Rt.setter
    def Rt(self, value):
        self._rt = value

    @property
    def Cp(self):
        return self._cp

    @Cp.setter
    def Cp(self, value):
        self._cp = value

    @property
    def Datum(self):
        return self._datum

    @Datum.setter
    def Datum(self, value):
        self._datum = value


class WorkingShift:

    def __init__(self, user_id, work_date):
        self._xId = None
        self._user_id = user_id
        # self._starttime = None
        # self._endtime = None
        self._work_shift_date = work_date  # starttime.strftime("%Y-%m-%d") #("%Y-%m-%d %H:%M:%S")
        self._custom_worklevel_name = None
        self._working_shift_type = None
        self._shift_schedules: list[Type[ScheduleRow]] = []
        self._event_recs: list[Type[EventRec]] = []
        self._phone_calls = 0
        self._last_schedule_rec = None
        # self._schedule_work_time = None
        self._availability_time = 0
        self._call_time_outside_planned = 0
        self._work_time = {}

    @property
    def xId(self):
        return self._xId

    @xId.setter
    def xId(self, value):
        self._xId = value

    @property
    def User_id(self):
        return self._user_id

    @User_id.setter
    def User_id(self, value):
        self._user_id = value

    @property
    def Working_shift_type(self):
        return self._working_shift_type

    @Working_shift_type.setter
    def Working_shift_type(self, value):
        self._working_shift_type = value

    @property
    def Starttime(self):
        result = self.First_schedule_rec.Starttime
        return result

    @property
    def Endtime(self):
        result = self.Last_schedule_rec.Endtime
        return result

    @property
    def Work_shift_date(self):
        return self._work_shift_date

    @Work_shift_date.setter
    def Work_shift_date(self, value):
        self._work_shift_date = value

    @property
    def Shift_schedules(self):
        return self._shift_schedules

    @property
    def Phone_calls(self):
        return self._phone_calls

    @property
    def Event_recs(self):
        return self._event_recs
    
    @Event_recs.setter
    def Event_recs(self, value):
        self._event_recs = value

    @property
    def Schedule_Active_work_time(self):
        total_work_time = 0  # Totala sekunder för arbetstid
        pause_and_break_time = 0  # Totala sekunder för pauser och raster
        post_shift_call_time_seconds = 0  # Tid för samtal efter skiftets slut

        # Beräkna total arbetstid och paus/rasttid
        for schedule in self.Calc_schedules:
            if schedule.Orig_type == 'Shift':
                total_work_time += (schedule.Endtime - schedule.Starttime).total_seconds()
            elif schedule.Orig_type == 'Event' and schedule.Event in ['Paus', 'Rast']:
                pause_and_break_time += (schedule.Endtime - schedule.Starttime).total_seconds()

        # Lägg till tid för samtal som tas emot efter skiftets slut
        shift_end = self.Endtime  # Antag att detta är skiftets slut
        for event_rec in self.Event_recs:
            if event_rec.Agent_status == 'onCall' and event_rec.Starttime >= shift_end:
                post_shift_call_time_seconds += (event_rec.Endtime - event_rec.Starttime).total_seconds()

        # Beräkna den totala aktiva arbetstiden: total arbetstid minus pauser/raster plus samtalstid efter skiftets slut
        active_work_time = total_work_time - pause_and_break_time + post_shift_call_time_seconds

        return active_work_time
    
    @property
    def Schedule_work_time(self):
        result = 0
        alpha = 0
        for curr_schedule in self.Calc_schedules:
            if curr_schedule.Orig_type == 'Shift':
                alpha = (curr_schedule.Endtime - curr_schedule.Starttime).seconds
            elif curr_schedule.Orig_type == 'Event':
                if curr_schedule.Event == 'Paus':
                    alpha = (curr_schedule.Endtime - curr_schedule.Starttime).seconds
                elif curr_schedule.Event == 'Rast':
                    alpha = 0
                else:
                    alpha = 0

            result = result + alpha

        return result

    @property
    def Availability_time(self):
        return self._availability_time

    @property
    def Call_time_outside_planned(self):
        return self._call_time_outside_planned

    @property
    def Work_time(self):
        return self._work_time

    @property
    def First_schedule_rec(self):
        result = None
        if len(self.Shift_schedules) > 0:
            result = self.Shift_schedules[0]
        return result

    @property
    def Last_schedule_rec(self):
        result = None
        if len(self.Shift_schedules) > 0:
            result = self.Shift_schedules[len(self.Shift_schedules) - 1]
        return result

    @property
    def Calc_schedules(self):
        result = None
        last_schedule = None
        calc_schedules_recs: list[Type[ScheduleRow]] = []
        if len(self.Shift_schedules) > 0:
            for shift_sch in self.Shift_schedules:
                if last_schedule is None:
                    new_schedule = ScheduleRow()
                    new_schedule.Starttime = shift_sch.Starttime
                    new_schedule.Orig_type = shift_sch.Orig_type
                    new_schedule.Type = shift_sch.Type
                    new_schedule.Event = shift_sch.Event
                    last_schedule = shift_sch
                else:
                    if shift_sch.Starttime == last_schedule.Starttime and shift_sch.Endtime == last_schedule.Endtime:
                        # Do nothing
                        test = ''
                    else:
                        if shift_sch.Orig_type != last_schedule.Orig_type:
                            new_schedule.Endtime = last_schedule.Endtime
                            calc_schedules_recs.append(new_schedule)

                            new_schedule = ScheduleRow()
                            new_schedule.Starttime = shift_sch.Starttime
                            new_schedule.Orig_type = shift_sch.Orig_type
                            new_schedule.Type = shift_sch.Type
                            new_schedule.Event = shift_sch.Event
                        last_schedule = shift_sch

            new_schedule.Endtime = last_schedule.Endtime
            calc_schedules_recs.append(new_schedule)

        return calc_schedules_recs

        
    def calculate_active_and_available_time(self, working_shift):
        # Starta med schemalagd arbetstid (från SNAP)
        scheduled_work_time_seconds = sum((schedule.Endtime - schedule.Starttime).total_seconds() for schedule in self.Calc_schedules if schedule.Orig_type == 'Shift')

        # Justera för pauser och raster (från SNAP)
        pause_and_break_seconds = sum((schedule.Endtime - schedule.Starttime).total_seconds() for schedule in self.Calc_schedules if schedule.Event in ['Paus', 'Rast'])
        scheduled_work_time_seconds -= pause_and_break_seconds

        # Beräkna faktisk aktiv tid från Telias databas
        active_time_seconds = sum(event.Ht for event in working_shift.Event_recs if event.Agent_status not in ['paused'])

        # Hantera "Skriftlig NRI"
        nri_records = [schedule for schedule in self.Calc_schedules if schedule.Event == 'Skriftlig NRI']
        
        if nri_records:
            nri_start = min(record.Starttime for record in nri_records)
            active_time_seconds -= sum(event.Ht for event in working_shift.Event_recs if event.Time < nri_start)

        # Beräkna tillgänglig tid
        available_time_seconds = active_time_seconds  # Starta med aktiv tid och justera vid behov

        return scheduled_work_time_seconds / 3600, available_time_seconds / 3600  # Konvertera till timmar


    def AddScheduleRec(self, schedule_rec):
        self.Shift_schedules.append(schedule_rec)

    def ClearScheduleRecs(self):
        self.Shift_schedules.clear()

    def AddEventRec(self, event_rec):
        self.Event_recs.append(event_rec)

    @staticmethod
    def safe_strptime(date_str_or_datetime, date_format):
        if isinstance(date_str_or_datetime, datetime):
            return date_str_or_datetime

        if date_str_or_datetime == '00-00-00 00:00:00':
            logging.error(f"Ogiltig datumsträng hittad och omvandlad: {date_str_or_datetime}")
            date_str_or_datetime = '1900-01-01 00:00:00'

        try:
            return datetime.strptime(date_str_or_datetime, date_format)
        except ValueError as e:
            logging.error(f"Ogiltig datumsträng: {date_str_or_datetime}, Fel: {e}")
            return None

    def SummarizeEventRecsTest(self):
        # Steg 2: Beräkna den totala schemalagda arbetstiden
        scheduled_work_time_seconds = sum(
            (schedule.Endtime - schedule.Starttime).total_seconds()
            for schedule in self.Calc_schedules
            if schedule.Orig_type == 'Shift'
        )

        # Steg 2: Beräkna totala sekunder för pauser och raster från SNAP
        pause_and_break_seconds = sum(
            (schedule.Endtime - schedule.Starttime).total_seconds()
            for schedule in self.Calc_schedules
            if schedule.Event in ['Paus', 'Rast']
        )
            
        # Steg 2: Beräkna den förväntade aktiva tiden
        expected_active_time_seconds = scheduled_work_time_seconds - pause_and_break_seconds

        # Steg 3: Initiera variabel för att samla den faktiska aktiva tiden
        actual_active_time_seconds = 0

        # Steg 3 och 4: Gå igenom varje händelserekord för att beräkna den faktiska aktiva tiden
        for curr_event_rec in self.Event_recs:
            if curr_event_rec.Agent_status in ['onCall', 'ready', 'wrapup']:
                schedule_overlap = self.find_schedule_overlap(curr_event_rec)
                
                if schedule_overlap:
                    overlap_start = max(curr_event_rec.Starttime, schedule_overlap.Starttime)
                    overlap_end = min(curr_event_rec.Endtime, schedule_overlap.Endtime)
                    overlap_duration_seconds = max((overlap_end - overlap_start).total_seconds(), 0)
                    
                    actual_active_time_seconds += overlap_duration_seconds

        # Steg 5: Hantera tillgänglig tid baserat på regler för överlappning med pauser
        # Not: Ytterligare logik kan behövas här beroende på specifika regler för hantering av överlappning.

        return actual_active_time_seconds, expected_active_time_seconds

    def find_schedule_overlap(self, event_rec):
        for schedule in self.Calc_schedules:
            if schedule.Orig_type == 'Shift' and not (event_rec.Endtime < schedule.Starttime or event_rec.Starttime > schedule.Endtime):
                return schedule
        return None

    def SummarizeEventRecs(self):
        alpha = 0
        for curr_event_rec in self.Event_recs:
            alpha += 1
            i = 0
            if alpha == 202 or alpha == 495:
                alpha = alpha

            if self.Work_time.get(curr_event_rec.Agent_status) is None:
                self.Work_time[curr_event_rec.Agent_status] = {}
                self.Work_time[curr_event_rec.Agent_status]['ht'] = 0
                self.Work_time[curr_event_rec.Agent_status]['rt'] = 0

            self.Work_time[curr_event_rec.Agent_status]['ht'] = self.Work_time[curr_event_rec.Agent_status][
                                                                    'ht'] + curr_event_rec.Ht
            self.Work_time[curr_event_rec.Agent_status]['rt'] = self.Work_time[curr_event_rec.Agent_status][
                                                                    'rt'] + curr_event_rec.Rt
            availability = 0
            call_time_outside = 0
            if curr_event_rec.Agent_status == 'onCall':
                self._phone_calls += 1
                curr_event_rec_endtime = '00-00-00 00:00:00'
                while i < len(self.Calc_schedules):
                    curr_schedule = self.Calc_schedules[i]
                    if curr_event_rec.Starttime >= curr_schedule.Starttime and curr_event_rec.Starttime <= curr_schedule.Endtime:
                        if curr_schedule.Orig_type == 'Shift':
                            if curr_event_rec.Endtime <= curr_schedule.Endtime:
                                curr_event_rec_endtime = curr_event_rec.Endtime
                                break
                            else:
                                if i == len(self.Calc_schedules) - 1:
                                    curr_event_rec_endtime = curr_event_rec.Endtime
                                elif self.Calc_schedules[i + 1] is not None:
                                    j = i
                                    while j < len(self.Calc_schedules):
                                        next_schedule = self.Calc_schedules[j]
                                        if curr_event_rec.Endtime <= next_schedule.Endtime:
                                            if next_schedule.Orig_type != 'shift':
                                                curr_event_rec_endtime = curr_schedule.Endtime
                                                call_time_outside = (
                                                            curr_event_rec.Endtime - curr_schedule.Endtime).seconds
                                            else:
                                                # This can happen if a call is made in Shift and proceeds over paus and
                                                # ends during next working shift
                                                curr_event_rec_endtime = curr_event_rec.Endtime
                                            break
                                        elif j == len(self.Calc_schedules) - 1:
                                            curr_event_rec_endtime = curr_event_rec.Endtime
                                        j += 1
                        else:
                            curr_event_rec_endtime = curr_event_rec.Starttime
                            call_time_outside = (
                                    curr_event_rec.Endtime - curr_event_rec.Starttime).seconds
                            break
                    i += 1

                logging.info("loopat: " + str(alpha) + " start: " + curr_event_rec.Starttime.strftime("%Y-%m-%d "
                                                                                                      "%H:%M:%S") +
                             ", end: " + curr_event_rec_endtime.strftime("%Y-%m-%d %H:%M:%S")+ ", Availability: " +
                             str((curr_event_rec_endtime - curr_event_rec.Starttime).seconds))
                availability = (curr_event_rec_endtime - curr_event_rec.Starttime).seconds

            self._availability_time = self._availability_time + availability
            self._call_time_outside_planned = self._call_time_outside_planned + call_time_outside

class ShiftPersonDates:

    def __init__(self, user_id):
        self._xId = None
        self._user_id = user_id
        # self._starttime = None  # starttime.strftime("%Y-%m-%d") #("%Y-%m-%d %H:%M:%S")
        # self._endtime = None
        # self._shift_dates: {Type[ShiftDate]} = {}
        self._working_shifts: list[Type[WorkingShift]] = []
        self._shift_schedules: list[Type[ScheduleRow]] = []
        self._event_recs: list[Type[EventRec]] = []

    @property
    def xId(self):
        return self._xId

    @xId.setter
    def xId(self, value):
        self._xId = value

    @property
    def User_id(self):
        return self._user_id

    @User_id.setter
    def User_id(self, value):
        self._user_id = value

    @property
    def Working_shifts(self):
        return self._working_shifts
    
    @Working_shifts.setter
    def Working_shifts(self, value):
        self._working_shifts = value
    
    def calculate_work_hour(self, shift_person):
        total_scheduled_work_seconds = 0
        paus_periods = [s for s in shift_person.Working_shifts[0].Shift_schedules if s.Event.lower() == 'paus']
        unique_overtids = {}

        for shift in shift_person.Working_shifts[0].Shift_schedules:
            if shift.Event in ('LH-kompP', 'Alla Teknikfel / Skift'):
                continue

            # Hantera och lagring av övertidsskift
            if shift.Event in ('Övertid i pengar', 'Övertid i pengar kval', 'Mertid i pengar'):
                key = (shift.Starttime, shift.Endtime)
                if key not in unique_overtids:
                    unique_overtids[key] = shift
                continue  

            start_time = shift.Starttime
            end_time = shift.Endtime

            if start_time is None or end_time is None:
                logging.info(f"Invalid shift times: start={start_time}, end={end_time}")
                continue

            if end_time < start_time:
                end_time += timedelta(days=1)

            total_scheduled_work_seconds += (end_time - start_time).total_seconds()

        for shift in unique_overtids.values():
            if not any(paus.Starttime <= shift.Starttime < paus.Endtime for paus in paus_periods):
                start_time = shift.Starttime
                end_time = shift.Endtime

                if start_time is None or end_time is None:
                    logging.info(f"Invalid shift times: start={start_time}, end={end_time}")
                    continue

                if end_time < start_time:
                    end_time += timedelta(days=1)

                total_scheduled_work_seconds += (end_time - start_time).total_seconds()

        return total_scheduled_work_seconds

    def calculate_active_time_for_shift(self, working_shift):
        total_scheduled_work_seconds = 0
        total_pause_seconds = 0
        overlap_seconds = 0

        shifts = [s for s in working_shift.Shift_schedules if s.Event == 'Skift' and s.Starttime is not None and s.Endtime is not None]
        pauses = [s for s in working_shift.Shift_schedules if s.Event == 'Paus' and s.Starttime is not None and s.Endtime is not None]
        overtimes = [s for s in working_shift.Shift_schedules if s.Event.startswith(('Övertid i pengar', 'Mertid i pengar')) and s.Starttime is not None and s.Endtime is not None]

        total_scheduled_work_seconds = sum((s.Endtime - s.Starttime).total_seconds() for s in shifts + overtimes)
        total_pause_seconds = sum((s.Endtime - s.Starttime).total_seconds() for s in pauses)

        for event_rec in working_shift.Event_recs:
            if event_rec.Agent_status in ['onCall', 'email']:
                if working_shift.Endtime < event_rec.Starttime:
                    overlap_seconds += (event_rec.Endtime - event_rec.Starttime).total_seconds()
                elif working_shift.Starttime <= event_rec.Starttime < working_shift.Endtime < event_rec.Endtime:
                    overlap_seconds += (event_rec.Endtime - working_shift.Endtime).total_seconds()

        total_active_work_seconds = total_scheduled_work_seconds - total_pause_seconds + overlap_seconds
        total_active_work_hours = total_active_work_seconds / 3600
        schedule_work_hours = total_scheduled_work_seconds / 3600

        return total_active_work_hours, schedule_work_hours

    def calculate_active_time_with_breaks_and_overlap(self, shift_person):
        total_scheduled_work_seconds = 0
        total_pause_seconds = 0
        overlap_seconds = 0
        
        shifts = [s for s in shift_person.Working_shifts[0].Shift_schedules if s.Event == 'Skift' and s.Starttime is not None and s.Endtime is not None]
        pauses = [s for s in shift_person.Working_shifts[0].Shift_schedules if s.Event == 'Paus' and s.Starttime is not None and s.Endtime is not None]
        overtimes = list({(s.Starttime, s.Endtime): s for s in shift_person.Working_shifts[0].Shift_schedules 
                        if s.Event.startswith(('Övertid i pengar', 'Mertid i pengar')) 
                        and s.Starttime is not None and s.Endtime is not None}.values())

        for paus in pauses:
            for overtime in overtimes[:]:
                if paus.Starttime == overtime.Starttime and paus.Endtime == overtime.Endtime:
                    overtimes.remove(overtime)
                    break

        schedule_work_seconds = self.calculate_work_hour(shift_person)

        lunch_seconds = sum(
            (schedule_row.Endtime - schedule_row.Starttime).total_seconds()
            for schedule_row in shift_person.Working_shifts[0].Shift_schedules
            if schedule_row.Event == 'Rast' and schedule_row.Starttime is not None and schedule_row.Endtime is not None
        )

        schedule_work_seconds -= lunch_seconds

        total_scheduled_work_seconds = sum(
            (schedule_row.Endtime - schedule_row.Starttime).total_seconds()
            for schedule_row in (shifts + overtimes)
        )

        for i, working_shift in enumerate(shift_person.Working_shifts):
            if working_shift.First_schedule_rec is None:
                logging.warning(f"Working shift {i} has no First_schedule_rec")
                continue

            if working_shift.Starttime is None or working_shift.Endtime is None:
                logging.warning(f"Working shift {i} has invalid time: start={working_shift.Starttime}, end={working_shift.Endtime}")
                continue

            pause_duration = sum(
                (schedule_row.Endtime - schedule_row.Starttime).total_seconds()
                for schedule_row in working_shift.Shift_schedules
                if schedule_row.Event in ['Paus', 'Rast'] and schedule_row.Starttime is not None and schedule_row.Endtime is not None
            )
            total_pause_seconds += pause_duration

            next_shift = shift_person.Working_shifts[i + 1] if i + 1 < len(shift_person.Working_shifts) else None
            next_shift_start = None
            if next_shift and next_shift.First_schedule_rec:
                next_shift_start = next_shift.First_schedule_rec.Starttime

            for event_rec in working_shift.Event_recs:
                if event_rec.Agent_status in ['onCall', 'email']:
                    event_start = event_rec.Starttime
                    event_end = event_rec.Endtime
                    if event_start is None or event_end is None:
                        logging.warning(f"Invalid event times: start={event_start}, end={event_end}")
                        continue
                    if event_start < working_shift.Endtime < event_end:
                        overlap_seconds += (event_end - working_shift.Endtime).total_seconds()
                    elif working_shift.Endtime <= event_start:
                        if next_shift_start is None or event_start < next_shift_start:
                            overlap_duration = min(
                                (event_end - event_start).total_seconds(),
                                (next_shift_start - event_start).total_seconds() if next_shift_start else float('inf')
                            )
                            overlap_seconds += overlap_duration
        
        total_active_work_seconds = total_scheduled_work_seconds + overlap_seconds
        total_active_work_hours = self.format_number_with_comma(total_active_work_seconds / 3600)

        schedule_work_hours = schedule_work_seconds / 3600
        schedule_work = self.format_number_with_comma(schedule_work_hours)

        return total_active_work_hours, schedule_work

    def format_number_with_comma(self, value):
        formatted_value = "{:.2f}".format(value)
        if '.' in formatted_value:
            return formatted_value.replace('.', ',')
        return formatted_value

    def time_str_to_seconds(self, time_str):
        parts = time_str.strip().split(':')
        if len(parts) == 3:
            hours, minutes, seconds = map(float, parts)
        else:
            hours, minutes = map(float, parts)
            seconds = 0
        return int(hours) * 3600 + int(minutes) * 60 + int(seconds)    
    
    def convert_hours_to_hh_mm_ss(self, hours):
        total_seconds = hours * 3600
        hh = int(total_seconds // 3600)
        mm = int((total_seconds % 3600) / 60)
        ss = int(total_seconds % 60)
        
        return f"{hh}:{str(mm).zfill(2)}:{str(ss).zfill(2)}"
    
    def convert_time_format(self, time_str):
        hours, minutes = map(float, time_str.split(":"))
        hours = int(hours)
        minutes = int(minutes)

        if hours == 24: hours = 0
        time_obj = datetime.strptime(f"{hours}:{minutes}", "%H:%M")

        return time_obj.strftime("%H:%M")

    def get_schedule_row_by_event(self, shift_schedules, event_rec):
        if isinstance(event_rec.Starttime, str):
            event_rec_starttime = datetime.strptime(event_rec.Starttime, "%Y-%m-%d %H:%M:%S")
            event_rec_endtime = datetime.strptime(event_rec.Endtime, "%Y-%m-%d %H:%M:%S")
        else:
            event_rec_starttime = event_rec.Starttime
            event_rec_endtime = event_rec.Endtime

        for schedule_row in shift_schedules:
            schedule_row_starttime = datetime.strptime(schedule_row.Starttime, "%Y-%m-%d %H:%M:%S") if isinstance(schedule_row.Starttime, str) else schedule_row.Starttime
            schedule_row_endtime = datetime.strptime(schedule_row.Endtime, "%Y-%m-%d %H:%M:%S") if isinstance(schedule_row.Endtime, str) else schedule_row.Endtime
            
            if ( (schedule_row_starttime == event_rec_starttime) and (schedule_row_endtime != event_rec_endtime) 
                ) or (schedule_row_starttime <= event_rec_starttime <= schedule_row_endtime):
                return schedule_row
            
        return None

    @staticmethod
    def find_next_shift(shift_schedules, current_schedule_row, extra_time=0):
        current_endtime = current_schedule_row.Endtime if not isinstance(current_schedule_row.Endtime, str) else datetime.strptime(current_schedule_row.Endtime, "%Y-%m-%d %H:%M:%S")
        collector = []

        for s in shift_schedules:
            if isinstance(s.Starttime, str):
                s_starttime = datetime.strptime(s.Starttime, "%Y-%m-%d %H:%M:%S")
            else:
                s_starttime = s.Starttime

            s_starttime += timedelta(seconds=extra_time)
            if s_starttime == current_endtime:
                collector.append(s)

        return collector[-1] if len(collector) > 0 else None

    def GetWorkingShift(self, shift_d_str):
        if isinstance(shift_d_str, str):
            shift_d = datetime.strptime(shift_d_str, "%Y-%m-%d")
        else:
            shift_d = shift_d_str

        result = None
        for work_sh in self.Working_shifts:
            if work_sh.Work_shift_date.strftime("%Y-%m-%d") == shift_d.strftime("%Y-%m-%d"):
                result = work_sh
                break
        return result

    def create_event_records_from_schedules(self, curr_person):
            for work_shift in curr_person.Working_shifts:
                for schedule_rec in work_shift.Shift_schedules:
                    if(schedule_rec.StarttimePeriod == '2024-04-22 14:45:00') : 
                        logging.info("Test")
                    new_event_rec = EventRec()
                    new_event_rec.User_id = schedule_rec.User_id
                    new_event_rec.Starttime = schedule_rec.Starttime
                    new_event_rec.Endtime = schedule_rec.Endtime
                    new_event_rec.Agent_status = '- ' + schedule_rec.Event
                    new_event_rec.Custom_worklevel_name = 'DefaultLevel'

                    new_event_rec.Ht = 0
                    new_event_rec.Rt = 0
                    new_event_rec.Cp = 0
                    new_event_rec.Datum = schedule_rec.Starttime.date()

                    work_shift.AddEventRec(new_event_rec)

    def WorkingShiftExcist(self, shift_d):
        if self.GetWorkingShift(shift_d) is not None:
            result = True
        else:
            result = False
        return result

    def AddWorkingShift(self, work_shift):
        if not self.WorkingShiftExcist(work_shift.Work_shift_date):
            self.Working_shifts.append(work_shift)

    @property
    def Shift_schedules(self):
        return self._shift_schedules

    @property
    def Event_recs(self):
        return self._event_recs
    
    def calculate_time_status(self, event_recs, status, workLevelMatch=False):
        total_event_seconds = 0
        filtered_events = []
        allowed_events = {
            'Skift': True,
            'Kval OB': True,
            'LH-kompP': True,
            'Enkel OB': True,
            'Förhöjt OB': True,
            'Mertid i pengar': True,
            'Övertid i pengar': True,
            'Övertid i pengar kval': True,
            'Coachsamtal': True
        }

        testArrTest = []
        testArr = []

        self.remove_duplicates()
        for event_rec in event_recs:
            testArrTest.append(event_rec.Custom_worklevel_name.lower())
            if event_rec.Agent_status == status and (
                (workLevelMatch == False and event_rec.Custom_worklevel_name.lower() in self.custom_work_levels()) or
                (workLevelMatch == True and event_rec.Custom_worklevel_name.lower() not in self.custom_work_levels())
            ):
                testArr.append(event_rec.Custom_worklevel_name.lower())
                event_start = event_rec.Starttime
                event_end = event_rec.Endtime

                if event_start is None or event_end is None:
                    logging.info(f"Invalid event times: start={event_start}, end={event_end}")
                    continue

                for shift_rec in self.Shift_schedules:
                    if shift_rec.Event in allowed_events:
                        shift_start = shift_rec.Starttime
                        shift_end = shift_rec.Endtime

                        if shift_start is None or shift_end is None:
                            logging.info(f"Invalid shift times: start={shift_start}, end={shift_end}")
                            continue

                        if event_start < shift_end and event_end > shift_start:
                            overlap_start = max(event_start, shift_start)
                            overlap_end = min(event_end, shift_end)
                            valid_event_duration = (overlap_end - overlap_start).total_seconds()

                            for pause_rec in self.Shift_schedules:
                                if pause_rec.Event.lower() in ('paus', 'rast') and pause_rec.Starttime < overlap_end:
                                    pause_overlap_start = max(overlap_start, pause_rec.Starttime)
                                    pause_overlap_end = min(overlap_end, pause_rec.Endtime)

                                    if pause_overlap_start < pause_overlap_end:
                                        pause_duration = (pause_overlap_end - pause_overlap_start).total_seconds()
                                        valid_event_duration -= pause_duration

                            if valid_event_duration > 0:
                                total_event_seconds += valid_event_duration
                                filtered_events.append(event_rec)

        return total_event_seconds / 3600

    def remove_duplicates(self):
        seen = set()
        unique_schedules = [schedule for schedule in self.Shift_schedules if (schedule.Starttime, schedule.Endtime) not in seen and not seen.add((schedule.Starttime, schedule.Endtime))]
        self._shift_schedules = unique_schedules

    def calculate_time_status_AHT(self, event_recs):
        call_time = sum(event.Ht for event in event_recs if event.Agent_status == 'onCall' and event.Ht is not None)
        wrapup_time = sum(event.Ht for event in event_recs if event.Agent_status == 'wrapup' and event.Ht is not None)
        
        num_calls = len([event_rec for event_rec in event_recs if event_rec.Agent_status == 'onCall'])
        
        aht_seconds = (call_time + wrapup_time) / num_calls if num_calls > 0 else 0
        
        return aht_seconds


    def custom_work_levels(self):
        return [
            "ansvar", "aqua", "chatt", "delonghi", "ido6", "kundtj",
            "medlyssning400", "mkb", "mkbtelia", "predef3", "sekretess",
            "str", "text", "trafikverket"
        ]
    
    def AddScheduleRec(self, schedule_rec):
        self.Shift_schedules.append(schedule_rec)

    def AddEventRec(self, event_rec):
        # work_shift_date = event_rec.StartTime.strftime("%Y-%m-%d")
        work_shift = self.GetWorkingShift(event_rec.Starttime)  # .strftime("%Y-%m-%d"))
        if work_shift is not None:
            work_shift.AddEventRec(event_rec)
        # self.Event_recs.append(event_rec)

    def CalcWorkShiftSchedule(self):
        # starttime.strftime("%Y-%m-%d") #("%Y-%m-%d %H:%M:%S")
        # x = datetime.datetime(2018, 6, 1, 10, 1, 5)
        # y = datetime.datetime(2018, 6, 1, 10, 1, 5) + timedelta(hours=5)
        # (y>x) -> True
        last_schedule = None
        curr_work_shift = None
        i = 0
        for curr_schedule in self.Shift_schedules:
            i += 1
            if last_schedule is None:
                curr_work_shift = self.GetWorkingShift(curr_schedule.Starttime)  # .strftime("%Y-%m-%d"))
                
                if curr_work_shift is not None:
                    curr_work_shift.AddScheduleRec(curr_schedule)
                last_schedule = curr_schedule
            else:
                if curr_schedule.Starttime == last_schedule.Starttime and curr_schedule.Endtime == last_schedule.Endtime:
                    if curr_work_shift is not None:
                        curr_work_shift.AddScheduleRec(curr_schedule)
                elif curr_schedule.Starttime == last_schedule.Endtime:
                    if curr_work_shift is not None:
                        curr_work_shift.AddScheduleRec(curr_schedule)
                elif curr_work_shift is not None and curr_schedule.Starttime.strftime("%Y-%m-%d") == curr_work_shift.Work_shift_date.strftime(
                        "%Y-%m-%d"):
                    # Delete already collected schedule recs   
                    curr_work_shift.ClearScheduleRecs()
                    curr_work_shift.AddScheduleRec(curr_schedule)
                else:
                    curr_work_shift = self.GetWorkingShift(curr_schedule.Starttime)  # .strftime("%Y-%m-%d"))
                    if curr_work_shift is None:
                        break
                    curr_work_shift.AddScheduleRec(curr_schedule)
                last_schedule = curr_schedule

    def PutPhoneCallsToWorkShift(self):
        for curr_event in self.Event_recs:
            curr_w_shift = self.GetWorkingShift(curr_event.Starttime.strftime("%Y-%m-%d"))
            if (curr_w_shift is not None):
                curr_w_shift.AddEventRec(curr_event)

    def CalcWorkShiftScheduleII(self):
        # starttime.strftime("%Y-%m-%d") #("%Y-%m-%d %H:%M:%S")
        # x = datetime.datetime(2018, 6, 1, 10, 1, 5)
        # y = datetime.datetime(2018, 6, 1, 10, 1, 5) + timedelta(hours=5)
        # (y>x) -> True
        # fruits = ["apple", "banana", "cherry"]
        # for x in range(0, len(fruits)):
        #    t1 = fruits[x]
        #    print("t1=" + t1)
        for curr_w_shift in self.Working_shifts:
            i = 0
            next_day_excist = False
            first_schedule_of_date = None
            first_schedule_of_next_date = None
            while i < len(self.Shift_schedules):
                curr_schedule = self.Shift_schedules[i]
                if curr_schedule.Starttime.strftime("%Y-%m-%d") == curr_w_shift.Work_shift_date.strftime("%Y-%m-%d"):
                    if first_schedule_of_date is None:
                        first_schedule_of_date = curr_schedule
                    if curr_w_shift.Working_shift_type is None:
                        j = i
                        while j < len(self.Shift_schedules):
                            comp_schedule = self.Shift_schedules[j]
                            next_date = curr_w_shift.Work_shift_date + timedelta(days=1)
                            if comp_schedule.Starttime.strftime("%Y-%m-%d") == next_date.strftime("%Y-%m-%d"):
                                if first_schedule_of_next_date is None:
                                    first_schedule_of_next_date = comp_schedule
                                next_day_excist = True
                                if comp_schedule.Starttime.strftime("%H:%M:%S") == '00:00:00':
                                    curr_w_shift.Working_shift_type = "Night"
                                else:
                                    curr_w_shift.Working_shift_type = "Day"
                                break
                            j += 1
                    if not next_day_excist and curr_w_shift.Working_shift_type is None:
                        if first_schedule_of_date is not None:
                            if first_schedule_of_date.Starttime.strftime("%H:%M:%S") == '00:00:00':
                                if first_schedule_of_next_date is None:
                                    break
                        curr_w_shift.Working_shift_type = "Day"
                    if curr_w_shift.Working_shift_type == "Day":
                        curr_w_shift.AddScheduleRec(curr_schedule)
                    elif curr_w_shift.Working_shift_type == "Night":
                        x = 0
                        last_end_time = None
                        found_schedule_recs = False
                        while x < len(self.Shift_schedules):
                            night_schedule = self.Shift_schedules[x]
                            if not found_schedule_recs:
                                if night_schedule.Starttime.strftime(
                                        "%Y-%m-%d") == curr_w_shift.Work_shift_date.strftime("%Y-%m-%d"):
                                    found_schedule_recs = True
                                    last_end_time = night_schedule.Endtime + timedelta(hours=6)
                                    if not night_schedule.Starttime.strftime("%H:%M:%S") == '00:00:00':
                                        # First record not 00:00:00
                                        curr_w_shift.AddScheduleRec(night_schedule)
                            else:
                                if len(curr_w_shift.Shift_schedules) == 0:
                                    if night_schedule.Starttime.strftime("%Y-%m-%d %H:%M:%S") > last_end_time.strftime(
                                            "%Y-%m-%d %H:%M:%S"):
                                        curr_w_shift.AddScheduleRec(night_schedule)
                                    last_end_time = night_schedule.Endtime + timedelta(hours=6)
                                elif night_schedule.Starttime.strftime("%Y-%m-%d %H:%M:%S") < last_end_time.strftime(
                                        "%Y-%m-%d %H:%M:%S"):
                                    curr_w_shift.AddScheduleRec(night_schedule)
                                    last_end_time = night_schedule.Endtime + timedelta(hours=6)
                                    if x == len(self.Shift_schedules) - 1:
                                        i = len(self.Shift_schedules)
                                        break
                                else:
                                    # jump out of loop
                                    i = len(self.Shift_schedules)
                                    break
                            x += 1
                i += 1


class AvailabilitySummary:

    def __init__(self):
        self._xId = None
        self._starttime = None  # starttime.strftime("%Y-%m-%d") #("%Y-%m-%d %H:%M:%S")
        self._endtime = None
        self._shift_persons: list[Type[ShiftPersonDates]] = []
        self._report_dates = []

    @property
    def xId(self):
        return self._xId

    @xId.setter
    def xId(self, value):
        self._xId = value

    @property
    def Shift_persons(self):
        return self._shift_persons

    @property
    def Report_dates(self):
        return self._report_dates

    @property
    def Imported_event_recs(self):
        result = 0
        for shift_p in self.Shift_persons:
            for work_shift in shift_p.Working_shifts:
                result = result + len(work_shift.Event_recs)
        return result

    @property
    def Calculated_schedule_recs(self):
        result = 0
        for shift_p in self.Shift_persons:
            for work_shift in shift_p.Working_shifts:
                result = result + len(work_shift.Calc_schedules)
        return result

    def GetShiftPerson(self, user_id, Shift_persons = None):
        logging.info(f"Attempting to retrieve ShiftPersonDates for user ID: {user_id}")
        result = None

        if Shift_persons is None:
            for shift_p in self.Shift_persons:
                if shift_p.User_id == user_id:
                    result = shift_p
                    break
        else:
            for shift_p in Shift_persons:
                if shift_p.User_id == user_id:
                    result = shift_p
                    break
        
        if result is None:
            logging.info(f"No ShiftPersonDates found for user ID: {user_id}. Current Shift_persons list: {[sp.User_id for sp in self.Shift_persons]}")
        return result


    def PersonExcist(self, user_id):
        if self.GetShiftPerson(user_id) is not None:
            result = True
        else:
            result = False
        return result

    def AddShiftPerson(self, shift_person):
        if not self.PersonExcist(shift_person.User_id):
            self.Shift_persons.append(shift_person)

    def AddReportDate(self, report_d):
        # try:
        #    self.Report_dates[report_d] = report_d
        # except:
        #    logging.info("Report dates already contain " + report_d)
        if not self.ReportDateExcist(report_d):
            self.Report_dates.append(report_d)

    def GetReportDate(self, report_d):
        result = None
        # result = self.Shift_dates[report_d]
        for curr_d in self.Report_dates:
            if curr_d == report_d:
                result = curr_d
                break
        return result

    def ReportDateExcist(self, report_d):
        if self.GetReportDate(report_d) is not None:
            result = True
        else:
            result = False
        return result

    def CalcSchedule(self, user_id):
        shift_person = self.GetShiftPerson(user_id)
        remove_shift = []
        remove_schedule = []
        last_time = None
        report_date = self.Report_dates[0]
        night_shift = None
        for schedule_rec in shift_person.Shift_schedules:
            if night_shift is None:
                if schedule_rec.Starttime.strftime("%Y-%m-%d") == report_date:
                    if schedule_rec.Starttime.strftime("%H:%M:%S") == '00:00:00':
                        night_shift = True
                    else:
                        night_shift = True

            if schedule_rec.Starttime.strftime("%Y-%m-%d") == report_date:
                check_start_date = True
                # starttime.strftime("%Y-%m-%d") #("%Y-%m-%d %H:%M:%S")
                # x = datetime.datetime(2018, 6, 1, 10, 1, 5)
                # y = datetime.datetime(2018, 6, 1, 10, 1, 5) + timedelta(hours=5)
                # (y>x) -> True
