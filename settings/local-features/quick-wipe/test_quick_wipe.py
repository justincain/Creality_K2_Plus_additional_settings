import pathlib,unittest,copy
from collections import namedtuple
import jinja2
Coord=namedtuple('Coord','x y z e',defaults=[0,0,0,0])
env=jinja2.Environment(block_start_string='{%',block_end_string='%}',variable_start_string='{',variable_end_string='}')
text=pathlib.Path(__file__).with_name('quick_wipe.cfg').read_text().split('gcode:\n',1)[1]
template=env.from_string(text)
def failure(s):raise ValueError(s)
def printer():return {'gcode_macro QUICK_WIPE':dict(lift=5,retract=.6,wipes=1,travel_speed=120,wipe_speed=80),'toolhead':dict(homed_axes='xyz',position=Coord(175,175,40,0),axis_maximum=Coord(352.5,352,360,0)),'gcode_move':dict(gcode_position=Coord(175,175,39.9,30),position=Coord(175,175,40,30),speed_factor=1,extrude_factor=1),'configfile':{'settings':{'box':dict(clean_pos_left_x=160,clean_pos_right_x=170,clean_pos_middle_y=374,safe_pos_y=345)}},'print_stats':dict(state='printing'),'virtual_sdcard':dict(is_active=True),'pause_resume':dict(is_paused=False),'motor_control':dict(motor_ready=True,is_homing=False),'extruder':dict(can_extrude=True,target=260)}
def render(p=None,params=None):return template.render(printer=p or printer(),params=params or {},action_raise_error=failure)
def commands(s):return [l.strip() for l in s.splitlines() if l.strip() and not l.strip().startswith('#')]
class Tests(unittest.TestCase):
 def test_state_and_clearance_order(self):
  c=commands(render());self.assertLess(c.index('SAVE_GCODE_STATE NAME=K2_QUICK_WIPE_STATE'),c.index('M83'))
  self.assertLess(c.index('G0 Z10.0 F600.0'),c.index('G0 Y345 F7200.0'))
  self.assertLess(c.index('SET_LIMITS'),c.index('G0 Y374 F4800.0'))
  self.assertLess(c.index('G0 Y345 F4800.0'),c.index('RESTORE_LIMITS'))
  self.assertLess(c.index('G0 X175 Y175 F7200.0'),c.index('G0 Z39.9 F600.0'))
  self.assertIn('G1 E-0.6 F1800.0',c);self.assertIn('G1 E0.6 F1800.0',c)
  self.assertIn('RESTORE_GCODE_STATE NAME=K2_QUICK_WIPE_STATE MOVE=0',c)
  self.assertFalse(any(';' in x for x in c), 'Semicolon truncates commands even inside quoted RESPOND text')
  for prefix in ['M104','M109','M140','M190','M141','M191','M106','M220','M221','SET_PIN','SET_HEATER','G28','M8200','PAUSE','RESUME','BOX_','BED_MESH','SET_VELOCITY']:
   self.assertFalse(any(x.startswith(prefix) for x in c),prefix)
 def test_guard_cases(self):
  cases=[('print_stats','state','standby'),('virtual_sdcard','is_active',False),('pause_resume','is_paused',True),('toolhead','homed_axes','xy'),('motor_control','motor_ready',False),('motor_control','is_homing',True),('extruder','can_extrude',False),('extruder','target',0),('toolhead','position',Coord(175,175,346,0)),('gcode_move','gcode_position',Coord(155,175,40,0)),('gcode_move','position',Coord(351,175,40,0)),('gcode_move','speed_factor',0)]
  for section,key,value in cases:
   p=printer();p[section][key]=value
   with self.subTest(section=section,key=key),self.assertRaises(ValueError):render(p)
 def test_outside_print_area(self):
  p=printer();p['gcode_move']['position']=p['gcode_move']['gcode_position']=Coord(175,378,40,0)
  with self.assertRaises(ValueError):render(p)
 def test_geometry_guard(self):
  p=printer();p['configfile']['settings']['box']['clean_pos_middle_y']=370
  with self.assertRaises(ValueError):render(p)
 def test_parameter_guards(self):
  for params in [{'LIFT':'4'},{'LIFT':'nan'},{'RETRACT':'3'},{'WIPES':'4'},{'DRY_RUN':'2'}]:
   with self.subTest(params=params),self.assertRaises(ValueError):render(params=params)
 def test_dry_run_no_motion_even_idle(self):
  p=printer();p['print_stats']['state']='standby';p['toolhead']['homed_axes']='';p['extruder']['can_extrude']=False
  c=commands(render(p,{'DRY_RUN':'1'}));self.assertEqual(len(c),1);self.assertTrue(c[0].startswith('RESPOND'))
 def test_early_layer_stock_clearance(self):
  p=printer();p['toolhead']['position']=Coord(175,175,.3,0)
  self.assertIn('G0 Z49.7 F600.0',commands(render(p)))
 def test_feed_and_extrusion_factor_balance(self):
  p=printer();p['gcode_move'].update(speed_factor=2,extrude_factor=1.2)
  c=commands(render(p));self.assertIn('G0 Y345 F3600.0',c)
  self.assertIn('G1 E-0.5 F900.0',c);self.assertIn('G1 E0.5 F900.0',c)
if __name__=='__main__':unittest.main()
