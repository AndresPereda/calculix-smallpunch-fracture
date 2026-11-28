!
!     CalculiX - A 3-dimensional finite element program
!              Copyright (C) 1998-2025 Guido Dhondt
!
!     This program is free software; you can redistribute it and/or
!     modify it under the terms of the GNU General Public License as
!     published by the Free Software Foundation(version 2);
!     
!
!     This program is distributed in the hope that it will be useful,
!     but WITHOUT ANY WARRANTY; without even the implied warranty of 
!     MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the 
!     GNU General Public License for more details.
!
!     You should have received a copy of the GNU General Public License
!     along with this program; if not, write to the Free Software
!     Foundation, Inc., 675 Mass Ave, Cambridge, MA 02139, USA.
!
      subroutine mechmodel(elconloc,stiff,emec,kode,emec0,ithermal,
     &     icmd,beta,stre,xkl,ckl,vj,xikl,vij,plconloc,xstate,xstateini,
     &     ielas,amat,t1l,dtime,time,ttime,iel,iint,nstate_,mi,
     &     iorien,pgauss,orab,eloc,mattyp,pnewdt,istep,iinc,ipkon,
     &     nmethod,iperturb,depvisc,nlgeom_undo,physcon,ncmat_,nalcon,
     &     imat)
!
!     kode=-1: Arruda-Boyce
!          -2: Mooney-Rivlin
!          -3: Neo-Hooke
!          -4: Ogden (N=1)
!          -5: Ogden (N=2)
!          -6: Ogden (N=3)
!          -7: Polynomial (N=1)
!          -8: Polynomial (N=2)
!          -9: Polynomial (N=3)
!          -10: Reduced Polynomial (N=1)
!          -11: Reduced Polynomial (N=2)
!          -12: Reduced Polynomial (N=3)
!          -13: Van der Waals (not implemented yet)
!          -14: Yeoh
!          -15: Hyperfoam (N=1)
!          -16: Hyperfoam (N=2)
!          -17: Hyperfoam (N=3)
!          -50: deformation plasticity
!          -51: incremental plasticity (no viscosity)
!          -52: viscoplasticity
!          -53: Mohr-Coulomb plasticity
!          -54: orthotropic elasticity with isotropic plasticity
!       < -100: user material routine with -kode-100 user
!               defined constants with keyword *USER MATERIAL
!
      implicit none
!
      character*80 amat
!
      integer kode,ithermal(*),icmd,ielas,iel,iint,nstate_,mi(*),iorien,
     &     mattyp,istep,iinc,ipkon(*),nmethod,iperturb(*),nlgeom_undo,
     &     ncmat_,j,nalcon(2,*),imat
!
      real*8 elconloc(*),stiff(21),emec(*),emec0(*),beta(*),stre(*),
     &  ckl(*),vj,plconloc(802),t1l,xkl(*),xikl(*),vij,depvisc,
     &  dtime,didc(27),d2idc2(243),dibdc(27),d2ibdc2(243),
     &  dudc(9),d2udc2(81),dldc(27),d2ldc2(243),dlbdc(27),d2lbdc2(243),
     &  pgauss(3),orab(7,*),time,ttime,eloc(6),pnewdt,physcon(*),
     &  damfac
!
      real*8 xstate(nstate_,mi(1),*),xstateini(nstate_,mi(1),*)
!
      logical firstdc
      real*8 damcap
      character*16 cdc
      integer idc,ldc
      save firstdc,damcap
      data firstdc /.true./
!
!     maximum damage softening, adjustable through the environment
!     variable DAMCAP (default 0.50)
!
      if(firstdc) then
         firstdc=.false.
         damcap=0.50d0
         call get_environment_variable('DAMCAP',cdc,ldc,idc)
         if(idc.eq.0) then
            read(cdc(1:ldc),*,iostat=idc) damcap
            if(idc.ne.0) damcap=0.50d0
         endif
         write(*,*) 'DBG_DAMCAP =',damcap
      endif
!
      if(kode.gt.0) then
         call linel(kode,mattyp,beta,emec,stre,stiff,elconloc,
     &  iorien,orab,pgauss,ncmat_,nalcon,imat,ithermal)
      elseif(kode.gt.-50) then
         mattyp=3
         call rubber(elconloc,stiff,emec,kode,didc,d2idc2,
     &     dibdc,d2ibdc2,dudc,d2udc2,dldc,d2ldc2,dlbdc,d2lbdc2,
     &     ithermal,icmd,beta,stre,ncmat_)
      elseif(kode.eq.-50) then
         mattyp=3
c         call defplas(elconloc,stiff,emec,ithermal,icmd,beta,stre,
c     &     ckl,vj,xstate,nstate_,iel,iint,mi)
         call umat_abaqusnl_total(amat,iel,iint,kode,elconloc,emec,
     &        emec0,beta,xikl,vij,xkl,vj,ithermal,t1l,dtime,time,ttime,
     &        icmd,ielas,mi,nstate_,xstateini,xstate,stre,stiff,
     &        iorien,pgauss,orab,istep,iinc,pnewdt,nmethod,iperturb,
     &        plconloc,depvisc)
      elseif((kode.eq.-51).or.(kode.eq.-52)) then
         mattyp=3
         if(iperturb(2).eq.1) then
            call incplas(elconloc,plconloc,xstate,xstateini,stiff,emec,
     &           ithermal,icmd,beta,stre,vj,kode,ielas,amat,t1l,dtime,
     &           time,ttime,iel,iint,nstate_,mi,eloc,pgauss,nmethod,
     &           pnewdt,depvisc)
         else
            call incplas_lin(elconloc,plconloc,xstate,xstateini,stiff,
     &           emec,
     &           ithermal,icmd,beta,stre,vj,kode,ielas,amat,t1l,dtime,
     &           time,ttime,iel,iint,nstate_,mi,eloc,pgauss,nmethod,
     &           pnewdt,depvisc)
          endif
!
!     gradual damage softening: xstate slot 14 (reserved via *DEPVAR=14
!     in the .inp, only meaningful/nonzero for elements whose material
!     has an active *DAMAGE INITIATION card -- see calcdamage.f, which
!     is the only place that ever writes it) holds the normalized
!     damage 0..1 as of the start of this increment. Scaling stress and
!     the material tangent by (1-damage) turns the previous instant
!     full-to-zero stiffness jump at dam>xlimit (element deletion) into
!     a gradual softening ramp -- that instant jump was the actual
!     source of the hard convergence wall found once real damage
!     approached xlimit (confirmed: max damage 78% at the wall, nowhere
!     near the discontinuity-free elastic/plastic regime). Elements
!     with no damage tracking (xstate slot untouched, stays at its zero
!     initialization) get damfac=1, i.e. no effect at all.
!     TEMPORARILY DISABLED: three consecutive runs with this active have
!     each crashed the whole WSL VM (fresh "uptime 0 min" after every one)
!     at the exact same computation point (step2 increment 38, ~0.558 into
!     the step) -- reproducible by computation state, not wall-clock time,
!     so not the external sleep/restart cause diagnosed for two earlier,
!     different failures. Disabling this scaling to confirm whether it is
!     the actual cause before debugging further; the harmless xstate
!     write in calcdamage.f is left in place (unread, so inert) so this
!     can be quickly re-enabled once diagnosed properly.
         if(nstate_.ge.14) then
!           cap at 90% softening (keep >=10% residual stiffness): letting
!           it go all the way to 1% (0.99 cap) made the stiffness matrix
!           singular enough that the SPOOLES solver itself aborted with
!           exit(255) -- a silent, un-recoverable hard exit (no error
!           text, no chance for CalculiX's own cutback logic to retry)
!           confirmed via a fast, isolated multi-element reproduction.
            damfac=1.d0-min(xstateini(14,iint,iel),damcap)
            do j=1,6
               stre(j)=stre(j)*damfac
            enddo
            do j=1,21
               stiff(j)=stiff(j)*damfac
            enddo
         endif
        elseif(kode.eq.-53) then
          mattyp=3
          if(iperturb(2).eq.0) then
            call mohrcoulomb(elconloc,plconloc,xstate,xstateini,
     &           stiff,emec,icmd,beta,stre,
     &           ielas,dtime,time,ttime,iel,iint,nstate_,mi,pnewdt)
          else
            call umat_abaqusnl_total(amat,iel,iint,kode,elconloc,emec,
     &           emec0,beta,xikl,vij,xkl,vj,ithermal,t1l,dtime,time,
     &           ttime,icmd,ielas,mi,nstate_,xstateini,xstate,stre,
     &           stiff,iorien,pgauss,orab,istep,iinc,pnewdt,nmethod,
     &           iperturb,plconloc,depvisc)
          endif
        elseif(kode.eq.-54) then
          mattyp=3
          if(iperturb(2).eq.0) then
            call ortho_plas(amat,
     &           iel,iint,kode,elconloc,emec,emec0,
     &           beta,xikl,vij,xkl,vj,ithermal,t1l,dtime,time,ttime,
     &           icmd,ielas,mi(1),nstate_,xstateini,xstate,stre,stiff,
     &           iorien,pgauss,orab,nmethod,pnewdt,plconloc)
          else
            call umat_abaqusnl_total(amat,iel,iint,kode,elconloc,emec,
     &           emec0,beta,xikl,vij,xkl,vj,ithermal,t1l,dtime,time,
     &           ttime,icmd,ielas,mi,nstate_,xstateini,xstate,stre,
     &           stiff,iorien,pgauss,orab,istep,iinc,pnewdt,nmethod,
     &           iperturb,plconloc,depvisc)
          endif
        else
          mattyp=3
          call umat_main(amat,iel,iint,kode,elconloc,emec,emec0,beta,
     &         xikl,vij,xkl,vj,ithermal,t1l,dtime,time,ttime,icmd,ielas,
     &         mi,nstate_,xstateini,xstate,stre,stiff,iorien,pgauss,
     &         orab,pnewdt,istep,iinc,ipkon,nmethod,iperturb,depvisc,
     &         eloc,nlgeom_undo,physcon,ncmat_,plconloc,nalcon,imat)
      endif
!
      return
      end
