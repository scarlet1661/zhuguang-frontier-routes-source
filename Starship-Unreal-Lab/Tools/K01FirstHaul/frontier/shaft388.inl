// A bearing under rising thrust settles at line speed. As the
            // brake takes up strain its return shoe produces a slower beat.
            // Continuous phases survive head turns. No additional event sources.
            float Drive388=0.f;
            if(Cur.Stress388>.0001f){
                const float Return388=Cur.Return388;
                const float Shaft388=69.f+109.f*Cur.Slip388+17.f*Cur.Stress388-13.f*Return388+2.4f*Wander;
                const float Ripple388=Phase[26].wave(4.7f+3.6f*Return388+.31f*Trim);
                const float Rotor388=Phase[24].wave(Shaft388);
                const float Casing388=Phase[25].wave(2.037f*Shaft388+2.2f*Ripple388);
                const float Shoe388=Phase[27].wave(.676f*Shaft388+3.7f*Wander);
                Drive388=Cur.Stress388*((.059f*Rotor388+.021f*Casing388+.105f*Wash)
                    *(.94f+(.035f+.145f*Return388)*Ripple388)+Return388*(.047f*Shoe388+.075f*Vent));
            }
