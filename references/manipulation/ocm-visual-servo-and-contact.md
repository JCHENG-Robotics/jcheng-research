# OCM visual servoing and contact references

Accessed 2026-12-08. These sources motivate model structure and experimental
controls. OCM plate clearances and observed motion come from the OCM trials.

- François Chaumette and Seth Hutchinson, *Visual Servo Control, Part I:
  Basic Approaches*, IEEE Robotics & Automation Magazine 13(4), 2006.
  DOI [10.1109/MRA.2006.250573](https://doi.org/10.1109/MRA.2006.250573).
  Reviewed the introduction and control-model sections of the
  [author PDF](https://www-cvr.ai.uiuc.edu/ResPages/pdfs/ChaHut06.pdf).
  PBVS brings explicit geometry and its calibration sensitivity into the pose
  error. The OCM candidate uses horizontal position only.
- Berthold K. P. Horn, *Closed-form solution of absolute orientation using
  unit quaternions*, JOSA A 4(4), 1987. DOI
  [10.1364/JOSAA.4.000629](https://doi.org/10.1364/JOSAA.4.000629).
  Reviewed setup and corresponding-point formulation in the
  [author PDF](https://people.csail.mit.edu/bkph/papers/Absolute_Orientation.pdf).
  OCM solves the rigid known-scale version via SVD.
- Nikhil Chavan-Dafle, Rachel Holladay, and Alberto Rodriguez,
  *In-Hand Manipulation via Motion Cones*, RSS 2018,
  [10.15607/RSS.2018.XIV.058](https://doi.org/10.15607/RSS.2018.XIV.058).
  Reviewed the [arXiv v2 abstract and methods headings](https://arxiv.org/html/1810.00219).
  This motivates separating free-space and contact response, with no
  transfer of the paper's gripper geometry or success rates.
- Roman Kolbert, Nikhil Chavan-Dafle, and Alberto Rodriguez,
  *Experimental Validation of Contact Dynamics for In-Hand Manipulation*,
  [arXiv:1702.07252 v2](https://arxiv.org/abs/1702.07252), 2017. Abstract
  reviewed. Compliance, force identification and geometry motivate
  retaining model uncertainty in the PiPER X interpretation.
