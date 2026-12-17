# -*- coding: utf-8 -*-
"""
Interface for single-axis piezo stages used by qudi-core-HiM, e.g. an objective focus piezo such as the PI PIFOC
of the PALM microscope.

It is kept separate from the multi-axis stage interface (multi_axis_stage_interface.py) on purpose: its users are
different (focus logic instead of ROI logic) and it drives a single axis, so positions are plain floats instead of
dictionaries of axes.

-----------------------------------------------------------------------------------
qudi-core is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License
as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

Qudi is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with Qudi. If not, see <http://www.gnu.org/licenses/>.
-----------------------------------------------------------------------------------
"""

from abc import abstractmethod

from qudi.core.module import Base


class SingleAxisPiezoStage(Base):
    """Interface for hardware drivers of a single-axis piezo stage, e.g. an objective focus piezo used by a focus
    logic (autofocus, z stacks).

    Conventions shared by every method:
      - Unit: µm for every position and every step (constraints, get_pos, move_abs, move_rel).
      - Moves are blocking: move_abs and move_rel return once the target is reached, with the new position. There
        is no status / is_moving method.
      - Limits: a move whose target is outside [pos_min, pos_max] (or, for move_rel, whose step is larger than
        max_step) is refused with a ValueError, before any move.
      - Hardware errors are raised to the caller, not only logged.
      - The axis name used by the controller is an internal detail of the driver: it never appears in the
        parameters or return values of this interface (a driver may report it as an extra key of
        get_constraints).
    """

    @abstractmethod
    def get_constraints(self) -> dict:
        """Limits of the stage.

        Returns:
            dict: always the four keys
                'unit': 'um'
                'pos_min': float, lowest allowed position (µm)
                'pos_max': float, highest allowed position (µm)
                'max_step': float, largest allowed step of move_rel (µm, absolute value)
            Drivers may add other keys (e.g. the axis label of the controller).
        """
        pass

    @abstractmethod
    def get_pos(self) -> float:
        """Current position of the stage.

        Returns:
            float: position (µm).

        Raises:
            Exception raised by the hardware when the position cannot be read.
        """
        pass

    @abstractmethod
    def move_abs(self, target_pos: float) -> float:
        """Move to an absolute position and wait until it is reached.

        Args:
            target_pos: target position (µm), within [pos_min, pos_max].

        Returns:
            float: new position (µm), read once the move is done.

        Raises:
            ValueError: target_pos outside [pos_min, pos_max] (no move).
            Exception raised by the hardware when the move fails (raised, not only logged).
        """
        pass

    @abstractmethod
    def move_rel(self, step_dist: float) -> float:
        """Move by a step from the current position and wait until the target is reached.

        Args:
            step_dist: displacement (µm), positive or negative, abs(step) <= max_step.

        Returns:
            float: new position (µm), read once the move is done.

        Raises:
            ValueError: abs(step) > max_step, or current position + step outside [pos_min, pos_max] (no move).
            Exception raised by the hardware when the move fails (raised, not only logged).
        """
        pass
