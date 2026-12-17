# -*- coding: utf-8 -*-

"""
Author: F. Barho. Adapted to qudi-core by JB Fiche with AI.
Reformatted 2026-08-01.

This module contains the hardware class representing a Thorlabs motorized filterwheel.

-----------------------------------------------------------------------------------
qudi-core is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License
as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

Qudi is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with Qudi. If not, see <http://www.gnu.org/licenses/>.
-----------------------------------------------------------------------------------
"""

import pyvisa as visa

from qudi.core.configoption import ConfigOption
from qudi.interface.filter_wheel_interface import FilterWheelInterface


class ThorlabsMotorizedFilterWheel(FilterWheelInterface):
    """ Hardware class representing the Thorlabs motorized filterwheel.

    Example config for copy-paste:

      filter_wheel:
        module.Class: 'filter_wheel.thorlabs_filter_wheel.ThorlabsMotorizedFilterWheel'
        options:
          com_port: 'ASRL/dev/serial/by-id/usb-THORLABS_FW102C_FILTER_WHEEL_17012401591-if00-port0::INSTR'
          filter_definitions:
            - position: 1
              name: 700 +/- 37 nm
              allowed_wavelengths_nm:
                - 405
                - 488
                - 561
                - 640

    Description of the hardware provided by Thorlabs:
        These stepper-motor-driven filter wheels are designed for use in a host of automated applications including
        color CCD photography, fluorescence microscopy, and photometry. Each unit consists of a motorized housing
        and a preinstalled filter wheel with either 6 positions for Ø1" (Ø25 mm) optics or 12 positions
        for Ø1/2" (Ø12.5 mm) optics. Filter wheels of either type can also be purchased separately and installed
        by the user.
    """
    # config options
    _com_port = ConfigOption('com_port', missing='error')
    _filter_definitions = ConfigOption('filter_definitions', missing='error')

    # attributes
    _rm = None
    _fw = None
    _filters_by_position = {}
    position = 1

    def on_activate(self):
        """ Module activation method. """
        self._rm = visa.ResourceManager()
        try:
            self._fw = self._rm.open_resource(
                self._com_port,
                baud_rate=115200,
                write_termination="\r",
                read_termination="\r",
            )

            idn = self._query('*idn?')
            self.log.info('Connected to : {}'.format(idn))
        except visa.VisaIOError as e:
            self.log.error(f'Thorlabs filter wheel: Connection failed: {e} Check if device is switched on.')

        # define the filters by names
        for definition in self._filter_definitions:
            position = int(definition["position"])

            if position in self._filters_by_position:
                self.log.error(f"Filter position {position} is defined more than once.")

            self._filters_by_position[position] = {
                "name": str(definition["name"]),
                "allowed_wavelengths_nm": tuple(
                    int(wavelength)
                    for wavelength
                    in definition["allowed_wavelengths_nm"]
                ),
            }

        # if len(self._filternames) != self._num_filters or len(self._positions) != self._num_filters or len(
        #         self._allowed_lasers) != self._num_filters:
        #     self.log.warning('Please specify name, position, and allowed lasers for each filter')

    def on_deactivate(self):
        """ Disconnect from hardware on deactivation. """
        self._fw.close()
        self._rm.close()

    # ----------------------------------------------------------------------------------------------------------------------
    # Filterwheel interface functions
    # ----------------------------------------------------------------------------------------------------------------------

    def get_position(self):
        """ Get the current position, from 1 to 6 (or 12).
         @return position (int): number of the filterwheel position that is currently set """
        position = self._query('pos?')
        return int(position)

    def set_position(self, target_position):
        """ Set the position to a given value.
        The wheel will take the shorter path. If upward or downward are equivalent, the wheel take the upward path.

        @param: target_position (int): position number
        @return: error code (int): ok = 0 - error = -1
        """
        if target_position in self._filters_by_position:
            res = self._write(f"pos={int(target_position)}")
            self.log.info(res)
            return res
        else:
            self.log.error(f'Can not go to filter {target_position}. No filter was defined for the selected position')
            return -1

    def get_filter_dict(self):
        """ Return the filter definition as a dictionary.
        {
            1: {'name': '700 +/- 37 nm', 'allowed_wavelengths_nm': (405, 488, 561, 640)},
            2: {'name': '600 +/- 25 nm', 'allowed_wavelengths_nm': (405, 488, 561, 640)},
            3: {'name': '488 - 491 / 561 nm', 'allowed_wavelengths_nm': (405, 488, 561, 640)},
            4: {'name': '525 +/- 22.5 nm', 'allowed_wavelengths_nm': (405, 488, 561, 640)},
            5: {'name': '617 +/- 36 nm', 'allowed_wavelengths_nm': (405, 488, 561)},
            6: {'name': '460 +/- 25 nm', 'allowed_wavelengths_nm': (405, 561, 640)}
       }
        """
        return self._filters_by_position

    # ----------------------------------------------------------------------------------------------------------------------
    # Helper functions
    # ----------------------------------------------------------------------------------------------------------------------

    def _query(self, text):
        """ Send query, get and return answer
        @param: text (str): query to be sent
        @return: answer (str): string read from hardware communication port """
        self._write(text)
        answer = self._fw.read()
        return answer

    def _write(self, text):
        """ Write command, do not expect answer.
         @param: text (str): string to be written to hardware communication port
         @return: echo (str): string read from hardware communication port """
        self._fw.write(text)
        echo = self._fw.read()
        return echo
