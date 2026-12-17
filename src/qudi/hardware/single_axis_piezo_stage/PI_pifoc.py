# -*- coding: utf-8 -*-
"""
Author: F.Barho - adapted for qudi-core-HiM by JB Fiche using chatGPT
Created: 2021-01-12 -> translated into qudi-core-HiM on 2026-12-14
This file contains a class for the PI Pifoc piezo stage.

-----------------------------------------------------------------------------------
qudi-core is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License
as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

Qudi is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with Qudi. If not, see <http://www.gnu.org/licenses/>.
-----------------------------------------------------------------------------------
"""

import numpy as np
from qudi.core.configoption import ConfigOption
from qudi.interface.single_axis_piezo_stage_interface import SingleAxisPiezoStage
from pipython.pidevice.interfaces.piusb import PIUSB
from pipython.pidevice.gcscommands import GCSCommands
from pipython.pidevice.gcsmessages import GCSMessages
from pipython import pitools


# ======================================================================================================================
# Hardware class
# ======================================================================================================================

class PIFOC(SingleAxisPiezoStage):
    """ Class representing the PIFOC z axis positioning stage.

    Example config:

      pifoc:
        module.Class: 'single_axis_piezo_stage.PI_pifoc.PIFOC'
        options:
          controllername: 'E816'
          serialnumber: '110059675'
          pos_min: 0  # in um
          pos_max: 80  # in um
          max_step: 1  # in um
          starting_pos: 20  #in um
    """
    # config options
    _controllername = ConfigOption('controllername', missing='error')
    _serialnum = ConfigOption('serialnumber', missing='error')
    _pos_min = ConfigOption('pos_min', 0, missing='warn')  # in um
    _pos_max = ConfigOption('pos_max', 100, missing='warn')  # in um
    _max_step = ConfigOption('max_step', 1, missing='warn')  # in um
    _starting_pos = ConfigOption('starting_pos', 20, missing='warn')  # in um

    # attributes
    _gateway = None
    _axes = None
    _pidevice = None
    _axis_label = None

    def on_activate(self):
        """ Initialization: Connection to the dll.
        """
        try:
            # initalize the dll
            self._gateway = PIUSB()
            self._gateway.connect(serialnumber=self._serialnum, vid=0x1A72, pid=0x100A)
            self._pidevice = GCSCommands(GCSMessages(self._gateway))
            self.log.info(f"Connected: {self._pidevice.qIDN().strip()}")

            # Initialize the axis label and axis ID (single axis controller)
            self._axes = self._pidevice.axes  # this returns a list
            self._axis_label = self._axes[0]  # axes is actually a list of length 1 for the pifoc
            self.log.info(f'available axis: {self._axis_label}')

            # enable the axis
            pitools.startup(self._pidevice)

            max_range = pitools.getmaxtravelrange(self._pidevice, self._axes)
            self.log.debug(f'Controller travel range: {max_range}')

            # move piezo to its starting position
            if not self._pos_min <= self._starting_pos <= self._pos_max:
                self.log.error(f'starting_pos {self._starting_pos} outside [{self._pos_min}, {self._pos_max}]')
            self.move_abs(self._starting_pos)

        except Exception as e:
            self._close()
            self.log.error(f'Physik Instrumente PIFOC: Connection failed: {e}.')

    def on_deactivate(self):
        """ Stop all displacement and close connection when deactivating the module.
        """
        try:
            pitools.stopall(self._pidevice)
        except Exception as e:
            self.log.error(f'')
        self._close(f'Physik Instrumente PIFOC: stop all failed: {e}.')

    def _close(self):
        for name in ('_pidevice', '_gateway'):
            obj = getattr(self, name)
            if obj is not None:
                try:
                    obj.close()
                except Exception as err:
                    self.log.warning(f'PIFOC: closing {name} failed: {err}')
                setattr(self, name, None)


    def get_constraints(self):
        """ Retrieve the hardware constrains from the motor device.
        @return dict constraints
        """
        constraints = {
            'label': self._axis_label,
            'unit': 'um',
            'pos_min': self._pos_min,
            'pos_max': self._pos_max,
            'max_step': self._max_step
        }
        return constraints

    def get_pos(self):
        """ Gets current position of the stage.
        @return float: current position of the stage in µm
        """
        return float(self._pidevice.qPOS(self._axis_label)[self._axis_label])

    def move_abs(self, target_pos):
        """ Moves stage to absolute position (absolute movement).
        Use preferably the relative movement. move_abs does not implement a safety check if a too big step will be done.

        @param target_pos (float): target position (in um units)
        @return bool: error code (True: error False: ok)
        """
        constraints = self.get_constraints()
        err = False

        target_pos = np.round(target_pos, decimals=4)  # avoid error due to decimal overflow
        if constraints['pos_min'] <= target_pos <= constraints['pos_max']:
            try:
                pitools.moveandwait(self._pidevice, self._axis_label, target_pos)
            except Exception as e:
                err = True
                self.log.error(f'Physik Instrumente PIFOC error during stage movement: {e}')
        else:
            self.log.error(f'Physik Instrumente PIFOC - target position exceeds limits defined in parameters')

        return err

    def move_rel(self, step_dist):
        """ Moves stage in given direction (relative movement).

        @param step_dist (float): step (in um units) to move the stage
        @return bool: error code (True: error False: ok)
        """
        constraints = self.get_constraints()
        position = self.get_pos()
        target_pos = position + step_dist
        target_pos = np.round(target_pos, decimals=4)  # avoid error due to decimal overflow

        if (constraints['pos_min'] <= target_pos <= constraints['pos_max']) and (np.abs(step_dist) <= constraints['max_step']):
            err = self.move_abs(target_pos)
            return err
        elif np.abs(step_dist) > constraints['max_step']:
            self.log.error(f'Physik Instrumente PIFOC error: step size exceed limit value')
            return True
        else:
            self.log.error(f'Physik Instrumente PIFOC - target position exceeds limits defined in parameters')
            return True

    def get_status(self=None):
        """ Get the status of the stage.
        @return bool: return False if the servo motor is not available
        """
        err = pitools.getservo(self._pidevice)
        status_dict = {}
        status_dict[self._axis_label] = err
        return status_dict
